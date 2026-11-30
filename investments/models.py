from django.db import models


class Admin(models.Model):
    admin_id = models.AutoField(primary_key=True)
    full_name = models.CharField(max_length=120)
    email = models.EmailField(max_length=120, unique=True)
    password_hash = models.CharField(max_length=255)
    age = models.IntegerField()
    education = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    city = models.CharField(max_length=80)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'admins'

    def __str__(self):
        return f"{self.full_name} (Admin)"


class Agent(models.Model):
    agent_id = models.AutoField(primary_key=True)
    full_name = models.CharField(max_length=120)
    email = models.EmailField(max_length=120, unique=True)
    password_hash = models.CharField(max_length=255)
    age = models.IntegerField()
    education = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    city = models.CharField(max_length=80)
    specialization_or_goal = models.CharField(max_length=150)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'agents'

    def __str__(self):
        return f"{self.full_name} (Agent)"


class Customer(models.Model):
    customer_id = models.AutoField(primary_key=True)
    agent = models.ForeignKey(
        Agent,
        on_delete=models.DO_NOTHING,
        null=True,
        blank=True,
        db_column='agent_id',
        related_name='customers'
    )
    full_name = models.CharField(max_length=120)
    email = models.EmailField(max_length=120, unique=True)
    password_hash = models.CharField(max_length=255)
    age = models.IntegerField()
    education = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    city = models.CharField(max_length=80)
    specialization_or_goal = models.CharField(max_length=150)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'customers'

    def __str__(self):
        return f"{self.full_name} (Customer)"


class HealthcareService(models.Model):
    service_id = models.AutoField(primary_key=True)
    service_code = models.CharField(max_length=20, unique=True)
    service_name = models.CharField(max_length=120)
    category = models.CharField(max_length=60)
    risk_level = models.CharField(max_length=20, default='Moderate')
    min_investment = models.DecimalField(max_digits=12, decimal_places=2)
    expected_annual_return = models.DecimalField(max_digits=5, decimal_places=2)
    summary = models.TextField()
    is_available = models.BooleanField(default=True)
    FUND_STATUS_CHOICES = [("Active", "Active"), ("Under Review", "Under Review"), ("Closed", "Closed")]
    fund_status = models.CharField(max_length=20, choices=FUND_STATUS_CHOICES, default="Active")

    class Meta:
        managed = False
        db_table = 'healthcare_services'

    def __str__(self):
        return f"{self.service_code} - {self.service_name}"


class InvestmentPortfolio(models.Model):
    portfolio_id = models.AutoField(primary_key=True)
    portfolio_title = models.CharField(max_length=120)
    customer = models.ForeignKey(
        Customer,
        on_delete=models.DO_NOTHING,
        db_column='customer_id',
        related_name='customer_portfolios'
    )
    agent = models.ForeignKey(
        Agent,
        on_delete=models.DO_NOTHING,
        null=True,
        blank=True,
        db_column='agent_id',
        related_name='agent_portfolios'
    )
    invested_amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=30, default='Active')
    notes = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    services = models.ManyToManyField(
        HealthcareService,
        through='PortfolioServiceAllocation',
        related_name='portfolios'
    )

    class Meta:
        managed = False
        db_table = 'investment_portfolios'

    def __str__(self):
        return self.portfolio_title


class PortfolioServiceAllocation(models.Model):
    allocation_id = models.AutoField(primary_key=True)
    portfolio = models.ForeignKey(
        InvestmentPortfolio,
        on_delete=models.DO_NOTHING,
        db_column='portfolio_id',
        related_name='allocations'
    )
    service = models.ForeignKey(
        HealthcareService,
        on_delete=models.DO_NOTHING,
        db_column='service_id',
        related_name='service_allocations'
    )
    allocation_percent = models.DecimalField(max_digits=5, decimal_places=2, default=100.00)
    allocated_on = models.DateField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'portfolio_service_allocations'
        unique_together = (('portfolio', 'service'),)


class ComplianceDocument(models.Model):
    document_id = models.AutoField(primary_key=True)
    uploader_id = models.IntegerField()
    uploader_role_name = models.CharField(max_length=30)
    portfolio = models.ForeignKey(
        InvestmentPortfolio,
        on_delete=models.DO_NOTHING,
        null=True,
        blank=True,
        db_column='portfolio_id',
        related_name='documents'
    )
    document_title = models.CharField(max_length=150)
    document_type = models.CharField(max_length=50, default='KYC / Investment Brief')
    file_path = models.FileField(upload_to='vault/%Y/%m/')
    visibility_scope = models.CharField(max_length=40, default='ADMIN_AND_AGENT')
    verification_status = models.CharField(max_length=30, default='Pending Review')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'compliance_documents'

    def __str__(self):
        return self.document_title


class AuditLog(models.Model):
    log_id = models.AutoField(primary_key=True)
    actor_id = models.IntegerField(null=True, blank=True)
    action_type = models.CharField(max_length=40)
    target_table = models.CharField(max_length=60)
    details = models.CharField(max_length=255)
    logged_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'audit_logs'