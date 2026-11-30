import os
from functools import wraps
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.hashers import check_password
from django.http import FileResponse, HttpResponseForbidden, JsonResponse
from django.db.models import Q, Sum
from django.views.decorators.http import require_POST

from .models import (
    Admin,
    Agent,
    Customer,
    HealthcareService,
    InvestmentPortfolio,
    PortfolioServiceAllocation,
    ComplianceDocument,
    AuditLog,
)

from .forms import (
    RegistrationForm,
    LoginForm,
    ProfileUpdateForm,
    PortfolioForm,
    ServiceForm,
    DocumentUploadForm,
)


ROLE_MODEL_MAP = {
    'ADMIN': (Admin, 'admin_id', 'admins'),
    'AGENT': (Agent, 'agent_id', 'agents'),
    'CUSTOMER': (Customer, 'customer_id', 'customers'),
}


def get_user_role(user):
    if isinstance(user, Admin):
        return 'ADMIN'
    if isinstance(user, Agent):
        return 'AGENT'
    if isinstance(user, Customer):
        return 'CUSTOMER'
    return ''


def get_user_pk(user):
    if isinstance(user, Admin):
        return user.admin_id
    if isinstance(user, Agent):
        return user.agent_id
    if isinstance(user, Customer):
        return user.customer_id
    return None


def get_user_table_name(user):
    role_name = get_user_role(user)
    return ROLE_MODEL_MAP[role_name][2] if role_name in ROLE_MODEL_MAP else 'accounts'


def log_db_action(actor, action_type, target_table, details):
    AuditLog.objects.create(
        actor_id=get_user_pk(actor) if actor else None,
        action_type=action_type,
        target_table=target_table,
        details=details[:250],
    )


def get_logged_in_user(request):
    user_id = request.session.get('hf_user_id')
    role_name = (request.session.get('hf_role') or '').upper()
    if not user_id or role_name not in ROLE_MODEL_MAP:
        return None
    model_cls, pk_field, _ = ROLE_MODEL_MAP[role_name]
    return model_cls.objects.filter(**{pk_field: user_id, 'is_active': True}).first()


def role_required(allowed_roles=None):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = get_logged_in_user(request)
            if not user:
                messages.warning(request, "Please log in to access your HealFindeed workspace.")
                return redirect('auth')
            role_name = get_user_role(user)
            if allowed_roles and role_name not in allowed_roles:
                messages.error(request, f"Access Denied: Role '{role_name}' is not authorized for this resource.")
                return redirect('dashboard')
            request.hf_user = user
            request.hf_role = role_name
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


def _agent_vault_filter(agent_user, assigned_customer_ids):
    agent_pk = get_user_pk(agent_user)
    return (
        Q(uploader_role_name='CUSTOMER', uploader_id__in=assigned_customer_ids)
        | Q(portfolio__customer_id__in=assigned_customer_ids)
        | Q(uploader_role_name='AGENT', uploader_id=agent_pk)
    )


def _attach_uploader_names(documents):
    doc_list = list(documents)
    admin_ids = {d.uploader_id for d in doc_list if d.uploader_role_name == 'ADMIN'}
    agent_ids = {d.uploader_id for d in doc_list if d.uploader_role_name == 'AGENT'}
    customer_ids = {d.uploader_id for d in doc_list if d.uploader_role_name == 'CUSTOMER'}

    admin_map = {a.admin_id: a.full_name for a in Admin.objects.filter(admin_id__in=admin_ids)}
    agent_map = {ag.agent_id: ag.full_name for ag in Agent.objects.filter(agent_id__in=agent_ids)}
    customer_map = {c.customer_id: c.full_name for c in Customer.objects.filter(customer_id__in=customer_ids)}

    for doc in doc_list:
        if doc.uploader_role_name == 'ADMIN':
            doc.uploader_name = admin_map.get(doc.uploader_id, 'Admin')
        elif doc.uploader_role_name == 'AGENT':
            doc.uploader_name = agent_map.get(doc.uploader_id, 'Agent')
        elif doc.uploader_role_name == 'CUSTOMER':
            doc.uploader_name = customer_map.get(doc.uploader_id, 'Customer')
        else:
            doc.uploader_name = 'System User'
    return doc_list


def home_view(request):
    stats = {
        'total_services': HealthcareService.objects.filter(is_available=True).count(),
        'total_portfolios': InvestmentPortfolio.objects.count(),
        'total_capital': InvestmentPortfolio.objects.aggregate(total=Sum('invested_amount'))['total'] or Decimal('0.00'),
        'total_investors': Customer.objects.filter(is_active=True).count(),
    }
    featured_services = HealthcareService.objects.filter(is_available=True)[:3]
    return render(request, 'home.html', {
        'stats': stats,
        'featured_services': featured_services,
    })


def services_view(request):
    services = HealthcareService.objects.all().order_by('service_code')
    categories = HealthcareService.objects.values_list('category', flat=True).distinct()
    return render(request, 'services.html', {
        'services': services,
        'categories': categories,
    })


def auth_view(request):
    if get_logged_in_user(request):
        return redirect('dashboard')

    login_form = LoginForm()
    reg_form = RegistrationForm()
    active_tab = request.GET.get('tab', 'login')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'login':
            active_tab = 'login'
            login_form = LoginForm(request.POST)
            if login_form.is_valid():
                email = login_form.cleaned_data['email'].strip().lower()
                password = login_form.cleaned_data['password']
                selected_role = login_form.cleaned_data['role_choice']

                model_cls, _, table_name = ROLE_MODEL_MAP[selected_role]
                user = model_cls.objects.filter(email=email).first()

                matched_other_role = None
                if not user:
                    for other_role, (other_cls, _, _) in ROLE_MODEL_MAP.items():
                        if other_role != selected_role and other_cls.objects.filter(email=email).exists():
                            matched_other_role = other_role
                            break

                if not user and not matched_other_role:
                    messages.error(request, "No account found with that email in MySQL.")
                elif matched_other_role:
                    messages.error(
                        request,
                        f"Role mismatch: This email is registered under '{matched_other_role}', not '{selected_role}'."
                    )
                elif not user.is_active:
                    messages.error(request, "This account has been deactivated by the Admin.")
                elif not check_password(password, user.password_hash):
                    messages.error(request, "Invalid password.")
                else:
                    user_pk = get_user_pk(user)
                    request.session['hf_user_id'] = user_pk
                    request.session['hf_role'] = selected_role
                    log_db_action(user, 'LOGIN', table_name, f"{user.email} logged in as {selected_role}")
                    messages.success(request, f"Welcome back, {user.full_name} ({selected_role}).")
                    return redirect('dashboard')

        elif action == 'register':
            active_tab = 'register'
            reg_form = RegistrationForm(request.POST)
            if reg_form.is_valid():
                new_user = reg_form.save()
                role_name = get_user_role(new_user)
                table_name = get_user_table_name(new_user)
                log_db_action(
                    new_user,
                    'INSERT',
                    table_name,
                    f"Registered {new_user.full_name} ({role_name}, Age {new_user.age}, {new_user.education})"
                )
                request.session['hf_user_id'] = get_user_pk(new_user)
                request.session['hf_role'] = role_name
                messages.success(request, "Registration saved directly to MySQL! Welcome to HealFindeed.")
                return redirect('dashboard')

    return render(request, 'auth.html', {
        'login_form': login_form,
        'reg_form': reg_form,
        'active_tab': active_tab,
    })


def logout_view(request):
    user = get_logged_in_user(request)
    if user:
        log_db_action(user, 'LOGOUT', get_user_table_name(user), f"{user.email} logged out")
    request.session.flush()
    messages.info(request, "You have been securely logged out.")
    return redirect('home')


@role_required(['ADMIN', 'AGENT', 'CUSTOMER'])
def dashboard_view(request):
    user = request.hf_user
    role_name = request.hf_role
    user_pk = get_user_pk(user)
    search_q = request.GET.get('q', '').strip()

    profile_form = ProfileUpdateForm(instance=user)
    portfolio_form = PortfolioForm()
    doc_form = DocumentUploadForm()
    service_form = ServiceForm()

    admins_qs = Admin.objects.all().order_by('admin_id')
    agents_qs = Agent.objects.all().order_by('agent_id')
    customers_qs = Customer.objects.select_related('agent').all().order_by('customer_id')
    assigned_customers = Customer.objects.none()

    if role_name == 'ADMIN':
        portfolios = InvestmentPortfolio.objects.select_related('customer', 'agent').prefetch_related('services').all()
        documents = ComplianceDocument.objects.select_related('portfolio').all()
        all_users = list(admins_qs) + list(agents_qs) + list(customers_qs)
        services = HealthcareService.objects.all()
        audit_logs = AuditLog.objects.all().order_by('-logged_at')[:15]
        doc_form.fields['portfolio'].queryset = portfolios

    elif role_name == 'AGENT':
        assigned_customers = (
            Customer.objects.filter(agent=user, is_active=True)
            .prefetch_related('customer_portfolios')
            .order_by('full_name')
        )
        assigned_customer_ids = list(assigned_customers.values_list('customer_id', flat=True))
        portfolios = (
            InvestmentPortfolio.objects.select_related('customer', 'agent')
            .prefetch_related('services')
            .filter(Q(customer_id__in=assigned_customer_ids) | Q(agent=user))
            .distinct()
        )
        documents = (
            ComplianceDocument.objects.select_related('portfolio', 'portfolio__customer')
            .filter(_agent_vault_filter(user, assigned_customer_ids))
            .distinct()
        )
        all_users = assigned_customers
        services = HealthcareService.objects.filter(is_available=True)
        audit_logs = AuditLog.objects.filter(actor_id=user_pk).order_by('-logged_at')[:10]
        doc_form.fields['portfolio'].queryset = portfolios

    else:
        portfolios = InvestmentPortfolio.objects.select_related('customer', 'agent').prefetch_related('services').filter(
            customer=user
        )
        documents = ComplianceDocument.objects.select_related('portfolio').filter(
            Q(uploader_role_name='CUSTOMER', uploader_id=user_pk) | Q(uploader_role_name='ADMIN')
        )
        all_users = None
        services = HealthcareService.objects.filter(is_available=True)
        audit_logs = AuditLog.objects.filter(actor_id=user_pk).order_by('-logged_at')[:10]
        portfolio_form.fields['customer'].queryset = Customer.objects.filter(customer_id=user_pk)
        portfolio_form.initial = {'customer': user_pk, 'agent': user.agent_id}
        doc_form.fields['portfolio'].queryset = portfolios

    if search_q:
        portfolios = portfolios.filter(
            Q(portfolio_title__icontains=search_q)
            | Q(status__icontains=search_q)
            | Q(customer__full_name__icontains=search_q)
        )

    total_invested = portfolios.aggregate(total=Sum('invested_amount'))['total'] or Decimal('0.00')
    ordered_documents = _attach_uploader_names(documents.order_by('-uploaded_at'))

    return render(request, 'dashboard.html', {
        'profile_form': profile_form,
        'portfolio_form': portfolio_form,
        'doc_form': doc_form,
        'service_form': service_form,
        'portfolios': portfolios.order_by('-created_at'),
        'documents': ordered_documents,
        'all_users': all_users,
        'assigned_customers': assigned_customers,
        'admins_list': admins_qs,
        'agents_list': agents_qs,
        'customers_list': customers_qs,
        'services': services,
        'audit_logs': audit_logs,
        'total_invested': total_invested,
        'search_q': search_q,
    })


@role_required(['ADMIN', 'AGENT', 'CUSTOMER'])
@require_POST
def update_profile_view(request):
    user = request.hf_user
    table_name = get_user_table_name(user)
    form = ProfileUpdateForm(request.POST, instance=user)
    if form.is_valid():
        form.save()
        log_db_action(user, 'UPDATE', table_name, f"Updated profile for {user.email}")
        messages.success(request, f"Profile updated in MySQL table `{table_name}`.")
    else:
        for field, errs in form.errors.items():
            messages.error(request, f"{field}: {', '.join(errs)}")
    return redirect('dashboard')


def _persist_portfolio(form, user):
    role_name = get_user_role(user)
    portfolio = form.save(commit=False)
    if role_name == 'CUSTOMER':
        portfolio.customer = user
        if not portfolio.agent and user.agent:
            portfolio.agent = user.agent
    elif role_name == 'AGENT' and not portfolio.agent:
        portfolio.agent = user
    portfolio.save()

    selected_services = form.cleaned_data['selected_services']
    split_pct = round(Decimal('100.00') / Decimal(len(selected_services)), 2)
    for srv in selected_services:
        PortfolioServiceAllocation.objects.create(
            portfolio=portfolio,
            service=srv,
            allocation_percent=split_pct,
        )

    log_db_action(
        user,
        'AJAX_INSERT',
        'investment_portfolios',
        f"Created portfolio '{portfolio.portfolio_title}' (INR {portfolio.invested_amount})",
    )
    return portfolio


@role_required(['ADMIN', 'AGENT', 'CUSTOMER'])
@require_POST
def create_portfolio_view(request):
    user = request.hf_user
    form = PortfolioForm(request.POST)
    if form.is_valid():
        portfolio = _persist_portfolio(form, user)
        messages.success(request, f"Portfolio '{portfolio.portfolio_title}' created and linked to services in MySQL.")
    else:
        for field, errs in form.errors.items():
            messages.error(request, f"{field}: {', '.join(errs)}")
    return redirect('dashboard')


@role_required(['ADMIN', 'AGENT', 'CUSTOMER'])
@require_POST
def api_create_portfolio(request):
    user = request.hf_user
    role_name = request.hf_role
    user_pk = get_user_pk(user)
    form = PortfolioForm(request.POST)
    if role_name == 'CUSTOMER':
        form.fields['customer'].queryset = Customer.objects.filter(customer_id=user_pk)

    if not form.is_valid():
        return JsonResponse(
            {'status': 'error', 'errors': form.errors},
            status=400,
        )

    portfolio = _persist_portfolio(form, user)
    service_labels = [
        f"{srv.service_code} - {srv.service_name}"
        for srv in form.cleaned_data['selected_services']
    ]
    return JsonResponse(
        {
            'status': 'ok',
            'portfolio': {
                'portfolio_id': portfolio.portfolio_id,
                'portfolio_title': portfolio.portfolio_title,
                'invested_amount': str(portfolio.invested_amount),
                'status': portfolio.status,
                'customer_name': portfolio.customer.full_name if portfolio.customer else '',
                'agent_name': portfolio.agent.full_name if portfolio.agent else 'Unassigned',
                'services': service_labels,
                'notes': portfolio.notes or '',
            },
        },
        status=201,
    )


@role_required(['ADMIN', 'AGENT', 'CUSTOMER'])
def edit_portfolio_view(request, portfolio_id):
    user = request.hf_user
    role_name = request.hf_role
    user_pk = get_user_pk(user)
    portfolio = get_object_or_404(InvestmentPortfolio, portfolio_id=portfolio_id)

    if role_name == 'CUSTOMER' and portfolio.customer_id != user_pk:
        return HttpResponseForbidden("Customers can only edit their own portfolios.")

    if request.method == 'POST':
        form = PortfolioForm(request.POST, instance=portfolio)
        if form.is_valid():
            updated = form.save(commit=False)
            if role_name == 'CUSTOMER':
                updated.customer = user
            updated.save()

            PortfolioServiceAllocation.objects.filter(portfolio=updated).delete()
            selected_services = form.cleaned_data['selected_services']
            split_pct = round(Decimal('100.00') / Decimal(len(selected_services)), 2)
            for srv in selected_services:
                PortfolioServiceAllocation.objects.create(
                    portfolio=updated,
                    service=srv,
                    allocation_percent=split_pct,
                )

            log_db_action(user, 'UPDATE', 'investment_portfolios', f"Updated portfolio #{updated.portfolio_id}")
            messages.success(request, "Portfolio updated in MySQL.")
            return redirect('dashboard')
    else:
        form = PortfolioForm(
            instance=portfolio,
            initial={'selected_services': portfolio.services.all()},
        )
        if role_name == 'CUSTOMER':
            form.fields['customer'].queryset = Customer.objects.filter(customer_id=user_pk)

    return render(request, 'edit_portfolio.html', {'form': form, 'portfolio': portfolio})


@role_required(['ADMIN', 'AGENT', 'CUSTOMER'])
@require_POST
def delete_portfolio_view(request, portfolio_id):
    user = request.hf_user
    role_name = request.hf_role
    user_pk = get_user_pk(user)
    portfolio = get_object_or_404(InvestmentPortfolio, portfolio_id=portfolio_id)
    if role_name == 'CUSTOMER' and portfolio.customer_id != user_pk:
        return HttpResponseForbidden("You cannot delete another customer's portfolio.")
    title = portfolio.portfolio_title
    portfolio.delete()
    log_db_action(user, 'DELETE', 'investment_portfolios', f"Deleted portfolio '{title}'")
    messages.success(request, f"Portfolio '{title}' removed from MySQL.")
    return redirect('dashboard')


@role_required(['ADMIN'])
@require_POST
def create_service_view(request):
    user = request.hf_user
    form = ServiceForm(request.POST)
    if form.is_valid():
        srv = form.save()
        log_db_action(user, 'INSERT', 'healthcare_services', f"Added service {srv.service_code}")
        messages.success(request, f"Healthcare investment service '{srv.service_name}' added.")
    else:
        for field, errs in form.errors.items():
            messages.error(request, f"{field}: {', '.join(errs)}")
    return redirect('dashboard')


@role_required(['ADMIN'])
@require_POST
def delete_service_view(request, service_id):
    user = request.hf_user
    srv = get_object_or_404(HealthcareService, service_id=service_id)
    code = srv.service_code
    srv.delete()
    log_db_action(user, 'DELETE', 'healthcare_services', f"Removed service {code}")
    messages.success(request, f"Service {code} deleted.")
    return redirect('dashboard')


@role_required(['ADMIN'])
@require_POST
def toggle_user_status_view(request, user_id):
    admin_user = request.hf_user
    target_role = (request.POST.get('role') or 'CUSTOMER').upper()
    if target_role not in ROLE_MODEL_MAP:
        messages.error(request, "Invalid role specified.")
        return redirect('dashboard')

    model_cls, pk_field, table_name = ROLE_MODEL_MAP[target_role]
    target = get_object_or_404(model_cls, **{pk_field: user_id})

    if target_role == 'ADMIN' and target.admin_id == admin_user.admin_id:
        messages.warning(request, "You cannot deactivate your own Admin account.")
        return redirect('dashboard')

    target.is_active = not target.is_active
    target.save()
    log_db_action(
        admin_user,
        'UPDATE',
        table_name,
        f"Set is_active={target.is_active} for {target.email} ({target_role})",
    )
    messages.success(request, f"Updated active status for {target.full_name}.")
    return redirect('dashboard')


@role_required(['ADMIN', 'AGENT', 'CUSTOMER'])
@require_POST
def upload_document_view(request):
    user = request.hf_user
    role_name = request.hf_role
    form = DocumentUploadForm(request.POST, request.FILES)
    if role_name == 'AGENT':
        assigned_customer_ids = Customer.objects.filter(agent=user, is_active=True).values_list('customer_id', flat=True)
        form.fields['portfolio'].queryset = InvestmentPortfolio.objects.filter(
            Q(customer_id__in=assigned_customer_ids) | Q(agent=user)
        ).distinct()

    if form.is_valid():
        doc = form.save(commit=False)
        doc.uploader_id = get_user_pk(user)
        doc.uploader_role_name = role_name
        doc.visibility_scope = 'ADMIN_AND_AGENT' if role_name in ['CUSTOMER', 'AGENT'] else 'ALL_ROLES'
        doc.save()
        log_db_action(
            user,
            'UPLOAD',
            'compliance_documents',
            f"{role_name} uploaded '{doc.document_title}'",
        )
        messages.success(request, f"File '{doc.document_title}' uploaded and stored in MySQL & media vault.")
    else:
        for field, errs in form.errors.items():
            messages.error(request, f"{field}: {', '.join(errs)}")
    return redirect('dashboard')


@role_required(['ADMIN', 'AGENT', 'CUSTOMER'])
def download_document_view(request, document_id):
    user = request.hf_user
    role_name = request.hf_role
    user_pk = get_user_pk(user)
    doc = get_object_or_404(ComplianceDocument.objects.select_related('portfolio', 'portfolio__customer'), document_id=document_id)

    allowed = False
    if role_name == 'ADMIN':
        allowed = True
    elif role_name == 'AGENT':
        assigned_customer_ids = set(Customer.objects.filter(agent=user, is_active=True).values_list('customer_id', flat=True))
        is_assigned_customer_doc = (
            (doc.uploader_role_name == 'CUSTOMER' and doc.uploader_id in assigned_customer_ids)
            or (doc.portfolio and doc.portfolio.customer_id in assigned_customer_ids)
        )
        is_own_doc = (doc.uploader_role_name == 'AGENT' and doc.uploader_id == user_pk)
        allowed = is_assigned_customer_doc or is_own_doc
    elif role_name == 'CUSTOMER' and (
        (doc.uploader_role_name == 'CUSTOMER' and doc.uploader_id == user_pk)
        or doc.uploader_role_name == 'ADMIN'
    ):
        allowed = True

    if not allowed:
        return HttpResponseForbidden("You do not have permission to download this file.")

    if not doc.file_path or not os.path.exists(doc.file_path.path):
        messages.error(request, "File missing on server storage.")
        return redirect('dashboard')

    log_db_action(user, 'DOWNLOAD', 'compliance_documents', f"Downloaded '{doc.document_title}'")
    filename = os.path.basename(doc.file_path.name)
    return FileResponse(open(doc.file_path.path, 'rb'), as_attachment=True, filename=filename)


@role_required(['ADMIN', 'AGENT', 'CUSTOMER'])
@require_POST
def delete_document_view(request, document_id):
    user = request.hf_user
    role_name = request.hf_role
    user_pk = get_user_pk(user)
    doc = get_object_or_404(ComplianceDocument, document_id=document_id)
    if role_name != 'ADMIN' and not (doc.uploader_role_name == role_name and doc.uploader_id == user_pk):
        return HttpResponseForbidden("Only Admin or the original uploader can delete this document.")
    title = doc.document_title
    if doc.file_path and os.path.exists(doc.file_path.path):
        os.remove(doc.file_path.path)
    doc.delete()
    log_db_action(user, 'DELETE', 'compliance_documents', f"Deleted document '{title}'")
    messages.success(request, f"Document '{title}' deleted.")
    return redirect('dashboard')


def api_filter_services(request):
    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    risk = request.GET.get('risk', '').strip()

    qs = HealthcareService.objects.all().order_by('service_code')
    if q:
        qs = qs.filter(
            Q(service_name__icontains=q)
            | Q(service_code__icontains=q)
            | Q(summary__icontains=q)
        )
    if category:
        qs = qs.filter(category__iexact=category)
    if risk:
        qs = qs.filter(risk_level__iexact=risk)

    data = [
        {
            'service_id': s.service_id,
            'service_code': s.service_code,
            'service_name': s.service_name,
            'category': s.category,
            'risk_level': s.risk_level,
            'min_investment': float(s.min_investment),
            'expected_annual_return': float(s.expected_annual_return),
            'summary': s.summary,
            'is_available': s.is_available,
        }
        for s in qs
    ]
    return JsonResponse({'count': len(data), 'services': data})


@role_required(['ADMIN', 'AGENT'])
@require_POST
def api_verify_document(request, document_id):
    user = request.hf_user
    doc = get_object_or_404(ComplianceDocument, document_id=document_id)
    doc.verification_status = 'Verified' if doc.verification_status != 'Verified' else 'Pending Review'
    doc.save()
    log_db_action(
        user,
        'AJAX_UPDATE',
        'compliance_documents',
        f"Marked document #{doc.document_id} as {doc.verification_status}",
    )
    return JsonResponse({
        'status': 'ok',
        'document_id': doc.document_id,
        'verification_status': doc.verification_status,
    })


@role_required(['ADMIN'])
@require_POST
def admin_update_fund(request, service_id):
    service = get_object_or_404(HealthcareService, pk=service_id)
    min_inv = request.POST.get('min_investment')
    fund_status = request.POST.get('fund_status')
    if min_inv and fund_status in dict(HealthcareService.FUND_STATUS_CHOICES):
        service.min_investment = Decimal(min_inv)
        service.fund_status = fund_status
        service.is_available = fund_status != "Closed"
        service.save()
        log_db_action(
            request.hf_user,
            'UPDATE',
            'healthcare_services',
            f"Updated {service.service_code}: {service.min_investment} ({service.fund_status})",
        )
        messages.success(
            request,
            f"Updated {service.service_code}: ₹{service.min_investment} ({service.fund_status}).",
        )
    else:
        messages.error(request, "Please enter a valid investment amount and status.")
    return redirect("dashboard")


@role_required(['ADMIN'])
@require_POST
def admin_update_user_contact(request, user_id):
    target_role = (request.POST.get("role") or "CUSTOMER").upper()
    if target_role not in ("CUSTOMER", "AGENT"):
        messages.error(request, "Only customer and intermediary contact details can be edited here.")
        return redirect("dashboard")

    model_cls, pk_field, table_name = ROLE_MODEL_MAP[target_role]
    target_user = get_object_or_404(model_cls, **{pk_field: user_id})

    email = (request.POST.get("email") or "").strip().lower()
    city = (request.POST.get("city") or "").strip()
    phone = (request.POST.get("phone") or "").strip()

    if email and city and phone:
        target_user.email = email
        target_user.city = city
        target_user.phone = phone
        target_user.save()
        log_db_action(
            request.hf_user,
            'UPDATE',
            table_name,
            f"Updated contact details for {target_user.full_name} ({target_role})",
        )
        messages.success(request, f"Updated contact details for {target_user.full_name}.")
    else:
        messages.error(request, "Invalid email, city, or phone number.")

    return redirect("dashboard")


@role_required(['AGENT', 'ADMIN'])
@require_POST
def update_customer_portfolio_status_view(request, portfolio_id):
    user = request.hf_user
    role_name = request.hf_role
    user_pk = get_user_pk(user)

    portfolio = get_object_or_404(
        InvestmentPortfolio.objects.select_related('customer', 'agent'),
        portfolio_id=portfolio_id,
    )

    if role_name == 'AGENT':
        is_assigned = (
            (portfolio.customer and portfolio.customer.agent_id == user_pk)
            or (portfolio.agent_id == user_pk)
        )
        if not is_assigned:
            return HttpResponseForbidden("You can only update portfolios for customers assigned to you.")

    new_status = (request.POST.get('status') or '').strip()
    allowed_statuses = ('Active', 'Under Review', 'Closed')
    if new_status not in allowed_statuses:
        messages.error(request, "Invalid portfolio status selected.")
        return redirect('dashboard')

    portfolio.status = new_status
    portfolio.save()
    log_db_action(
        user,
        'UPDATE',
        'investment_portfolios',
        f"Updated portfolio #{portfolio.portfolio_id} ('{portfolio.portfolio_title}') status to {new_status}",
    )
    messages.success(
        request,
        f"Updated '{portfolio.portfolio_title}' ({portfolio.customer.full_name}) status to {new_status}."
    )
    return redirect('dashboard')

@role_required(['ADMIN'])
@require_POST
def admin_delete_user_view(request, user_id):
    admin_user = request.hf_user
    target_role = (request.POST.get('role') or '').upper()
    if target_role not in ('CUSTOMER', 'AGENT'):
        messages.error(request, "Only customer and intermediary accounts can be deleted here.")
        return redirect('dashboard')

    model_cls, pk_field, table_name = ROLE_MODEL_MAP[target_role]
    target = get_object_or_404(model_cls, **{pk_field: user_id})
    label = f"{target.full_name} ({target.email})"

    try:
        target.delete()
        log_db_action(
            admin_user,
            'DELETE',
            table_name,
            f"Deleted {target_role} account: {label}",
        )
        messages.success(request, f"Deleted {label} from MySQL table `{table_name}`.")
    except Exception as exc:
        messages.error(
            request,
            f"Could not delete {label} because linked records exist in MySQL ({exc}).",
        )

    return redirect('dashboard')