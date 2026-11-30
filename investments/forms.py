from django import forms
from django.contrib.auth.hashers import make_password
from django.db.models import Count
from .models import Admin, Agent, Customer, InvestmentPortfolio, HealthcareService, ComplianceDocument


class RegistrationForm(forms.ModelForm):
    role_choice = forms.ChoiceField(
        choices=[
            ('CUSTOMER', 'Customer'),
            ('AGENT', 'Intermediary (Agent)'),
            ('ADMIN', 'Admin'),
        ],
        initial='CUSTOMER',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Minimum 6 characters'})
    )

    class Meta:
        model = Customer
        fields = ['full_name', 'email', 'age', 'education', 'phone', 'city']
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter full name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'name@healfindeed.com'}),
            'age': forms.NumberInput(attrs={'class': 'form-control', 'min': 18, 'max': 100, 'placeholder': 'Must be 18+'}),
            'education': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., MBA Finance / MSc Biotech'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 9876543210'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City name'}),
        }

    def clean_age(self):
        age = self.cleaned_data.get('age')
        if age is None or age < 18:
            raise forms.ValidationError("Applicant must be at least 18 years old (DB CHECK constraint: age >= 18).")
        return age

    def clean_email(self):
        email = self.cleaned_data.get('email').strip().lower()
        email_exists = (
            Admin.objects.filter(email=email).exists()
            or Agent.objects.filter(email=email).exists()
            or Customer.objects.filter(email=email).exists()
        )
        if email_exists:
            raise forms.ValidationError("An account with this email already exists in MySQL.")
        return email

    def save(self, commit=True):
        role_name = self.cleaned_data.get('role_choice', 'CUSTOMER')
        password_hash = make_password(self.cleaned_data['password'])
        data = self.cleaned_data

        if role_name == 'ADMIN':
            user = Admin(
                full_name=data['full_name'],
                email=data['email'],
                password_hash=password_hash,
                age=data['age'],
                education=data['education'],
                phone=data['phone'],
                city=data['city'],
            )
        elif role_name == 'AGENT':
            user = Agent(
                full_name=data['full_name'],
                email=data['email'],
                password_hash=password_hash,
                age=data['age'],
                education=data['education'],
                phone=data['phone'],
                city=data['city'],
                specialization_or_goal='General Healthcare Advisory',
            )
        else:
            assigned_agent = (
                Agent.objects.filter(is_active=True)
                .annotate(cust_count=Count('customers'))
                .order_by('cust_count', 'agent_id')
                .first()
            )
            user = Customer(
                agent=assigned_agent,
                full_name=data['full_name'],
                email=data['email'],
                password_hash=password_hash,
                age=data['age'],
                education=data['education'],
                phone=data['phone'],
                city=data['city'],
                specialization_or_goal='General Healthcare Investment',
            )

        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    role_choice = forms.ChoiceField(
        choices=[
            ('CUSTOMER', 'Customer'),
            ('AGENT', 'Intermediary (Agent)'),
            ('ADMIN', 'Admin'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Registered email'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'})
    )


class ProfileUpdateForm(forms.Form):
    full_name = forms.CharField(max_length=120, widget=forms.TextInput(attrs={'class': 'form-control'}))
    age = forms.IntegerField(min_value=18, widget=forms.NumberInput(attrs={'class': 'form-control', 'min': 18}))
    education = forms.CharField(max_length=120, widget=forms.TextInput(attrs={'class': 'form-control'}))
    phone = forms.CharField(max_length=20, widget=forms.TextInput(attrs={'class': 'form-control'}))
    city = forms.CharField(max_length=80, widget=forms.TextInput(attrs={'class': 'form-control'}))
    specialization_or_goal = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

    def __init__(self, *args, instance=None, **kwargs):
        self.instance = instance
        if instance is not None and 'initial' not in kwargs:
            kwargs['initial'] = {
                'full_name': instance.full_name,
                'age': instance.age,
                'education': instance.education,
                'phone': instance.phone,
                'city': instance.city,
                'specialization_or_goal': getattr(instance, 'specialization_or_goal', ''),
            }
        super().__init__(*args, **kwargs)

    def clean_age(self):
        age = self.cleaned_data.get('age')
        if age is None or age < 18:
            raise forms.ValidationError("Age must be 18 or above.")
        return age

    def save(self, commit=True):
        if self.instance is None:
            raise ValueError("ProfileUpdateForm requires an instance to update.")
        self.instance.full_name = self.cleaned_data['full_name']
        self.instance.age = self.cleaned_data['age']
        self.instance.education = self.cleaned_data['education']
        self.instance.phone = self.cleaned_data['phone']
        self.instance.city = self.cleaned_data['city']
        if isinstance(self.instance, Agent):
            self.instance.specialization_or_goal = (
                self.instance.specialization_or_goal or 'General Healthcare Advisory'
            )
        elif hasattr(self.instance, 'specialization_or_goal'):
            self.instance.specialization_or_goal = self.cleaned_data.get('specialization_or_goal', '')
        if commit:
            self.instance.save()
        return self.instance


class PortfolioForm(forms.ModelForm):
    selected_services = forms.ModelMultipleChoiceField(
        queryset=HealthcareService.objects.filter(is_available=True),
        widget=forms.CheckboxSelectMultiple,
        required=True,
        help_text="Select one or more healthcare investment funds (M:N junction mapping)."
    )

    class Meta:
        model = InvestmentPortfolio
        fields = ['portfolio_title', 'customer', 'agent', 'invested_amount', 'status', 'notes']
        widgets = {
            'portfolio_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Oncology Diagnostics Growth Fund'}),
            'customer': forms.Select(attrs={'class': 'form-select'}),
            'agent': forms.Select(attrs={'class': 'form-select'}),
            'invested_amount': forms.NumberInput(attrs={'class': 'form-control', 'min': 1000, 'step': '0.01'}),
            'status': forms.Select(
                choices=[('Active', 'Active'), ('Under Review', 'Under Review'), ('Closed', 'Closed')],
                attrs={'class': 'form-select'}
            ),
            'notes': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Investment horizon or compliance remarks'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['customer'].queryset = Customer.objects.filter(is_active=True)
        self.fields['agent'].queryset = Agent.objects.filter(is_active=True)

    def clean_invested_amount(self):
        amt = self.cleaned_data.get('invested_amount')
        if amt is None or amt <= 0:
            raise forms.ValidationError("Invested amount must be greater than 0.")
        return amt


class ServiceForm(forms.ModelForm):
    class Meta:
        model = HealthcareService
        fields = [
            'service_code', 'service_name', 'category',
            'risk_level', 'min_investment', 'expected_annual_return', 'summary', 'is_available'
        ]
        widgets = {
            'service_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'HF-MED-07'}),
            'service_name': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Biotech / Hospital REIT / MedTech'}),
            'risk_level': forms.Select(
                choices=[('Low', 'Low'), ('Moderate', 'Moderate'), ('High', 'High')],
                attrs={'class': 'form-select'}
            ),
            'min_investment': forms.NumberInput(attrs={'class': 'form-control', 'min': 500}),
            'expected_annual_return': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'summary': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class DocumentUploadForm(forms.ModelForm):
    class Meta:
        model = ComplianceDocument
        fields = ['document_title', 'document_type', 'portfolio', 'file_path']
        widgets = {
            'document_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., KYC Identity & Tax Declaration'}),
            'document_type': forms.Select(
                choices=[
                    ('KYC & Identity Proof', 'KYC & Identity Proof'),
                    ('Investment Term Sheet', 'Investment Term Sheet'),
                    ('Clinical Asset Audit', 'Clinical Asset Audit'),
                    ('Regulatory Advisory', 'Regulatory Advisory'),
                ],
                attrs={'class': 'form-select'}
            ),
            'portfolio': forms.Select(attrs={'class': 'form-select'}),
            'file_path': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }