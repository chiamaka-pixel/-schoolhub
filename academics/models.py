from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from schools.models import School


class AcademicLevel(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='levels')
    name = models.CharField(max_length=100)
    order = models.PositiveIntegerField()

    class Meta:
        ordering = ['order']
        unique_together = ('school', 'name')

    def __str__(self):
        return f"{self.name} ({self.school.name})"


class AcademicSession(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='sessions')
    name = models.CharField(max_length=20)
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.school.name})"


class Term(models.Model):
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE, related_name='terms')
    name = models.CharField(max_length=50)
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} - {self.session.name}"


class Class(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='classes')
    level = models.ForeignKey(AcademicLevel, on_delete=models.CASCADE, related_name='classes')
    name = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.name}"


class Subject(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='subjects')
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20)

    class Meta:
        unique_together = ('school', 'code')

    def __str__(self):
        return f"{self.name} ({self.code})"


class Enrollment(models.Model):
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='enrollments')
    class_assigned = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='enrollments')
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE, related_name='enrollments')
    term = models.ForeignKey(Term, on_delete=models.CASCADE, related_name='enrollments')

    class Meta:
        unique_together = ('student', 'session', 'term')

    def __str__(self):
        return f"{self.student} - {self.class_assigned} ({self.term})"


class Result(models.Model):
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='results')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='results')
    term = models.ForeignKey(Term, on_delete=models.CASCADE, related_name='results')
    ca_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    exam_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    class Meta:
        unique_together = ('student', 'subject', 'term')

    @property
    def total_score(self):
        return self.ca_score + self.exam_score

    def __str__(self):
        return f"{self.student} - {self.subject} ({self.term})"


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = 'present', 'Present'
        ABSENT = 'absent', 'Absent'
        LATE = 'late', 'Late'
        EXCUSED = 'excused', 'Excused'

    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='attendance_records')
    class_assigned = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices)

    class Meta:
        unique_together = ('student', 'date')

    def __str__(self):
        return f"{self.student} - {self.date} - {self.status}"


class TimetableEntry(models.Model):
    class DayOfWeek(models.TextChoices):
        MONDAY = 'monday', 'Monday'
        TUESDAY = 'tuesday', 'Tuesday'
        WEDNESDAY = 'wednesday', 'Wednesday'
        THURSDAY = 'thursday', 'Thursday'
        FRIDAY = 'friday', 'Friday'

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='timetable_entries')
    class_assigned = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='timetable_entries')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='timetable_entries')
    teacher = models.ForeignKey('staff.Teacher', on_delete=models.SET_NULL, null=True, blank=True, related_name='timetable_entries')
    day_of_week = models.CharField(max_length=10, choices=DayOfWeek.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        ordering = ['day_of_week', 'start_time']

    def __str__(self):
        return f"{self.class_assigned} - {self.subject} ({self.day_of_week})"


class FeeType(models.Model):
    class Category(models.TextChoices):
        TUITION = 'tuition', 'Tuition'
        TRANSPORT = 'transport', 'Transport'
        UNIFORM = 'uniform', 'Uniform'
        EXAM = 'exam', 'Examination'
        ACTIVITY = 'activity', 'Activity'
        OTHER = 'other', 'Other'

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='fee_types')
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('school', 'name')
        ordering = ['category', 'name']

    def __str__(self):
        return f"{self.name} ({self.school.name})"


class FeeStructure(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='fee_structures')
    class_assigned = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='fee_structures')
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE, related_name='fee_structures')
    term = models.ForeignKey(Term, on_delete=models.CASCADE, related_name='fee_structures')
    fee_type = models.ForeignKey(FeeType, on_delete=models.CASCADE, related_name='fee_structures')
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    due_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('school', 'class_assigned', 'session', 'term', 'fee_type')
        ordering = ['session', 'term', 'class_assigned', 'fee_type']

    def clean(self):
        super().clean()
        # Ensure all related objects belong to the same school
        if self.class_assigned and self.class_assigned.school != self.school:
            raise ValidationError({'class_assigned': 'Class must belong to the same school.'})
        if self.session and self.session.school != self.school:
            raise ValidationError({'session': 'Academic session must belong to the same school.'})
        if self.term and self.term.session and self.term.session.school != self.school:
            raise ValidationError({'term': 'Term must belong to the same school.'})
        if self.fee_type and self.fee_type.school != self.school:
            raise ValidationError({'fee_type': 'Fee type must belong to the same school.'})

    def __str__(self):
        return f"{self.fee_type.name} - {self.class_assigned} ({self.session} {self.term})"


class StudentDiscount(models.Model):
    class DiscountType(models.TextChoices):
        PERCENTAGE = 'percentage', 'Percentage'
        FIXED = 'fixed', 'Fixed Amount'

    class Scope(models.TextChoices):
        FEE_TYPE = 'fee_type', 'Fee Type'
        FEE_STRUCTURE = 'fee_structure', 'Fee Structure'
        ALL = 'all', 'All Eligible Fees'

    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='discounts')
    scope = models.CharField(max_length=20, choices=Scope.choices, default=Scope.FEE_TYPE)
    fee_type = models.ForeignKey(FeeType, on_delete=models.CASCADE, related_name='student_discounts', null=True, blank=True)
    fee_structure = models.ForeignKey(FeeStructure, on_delete=models.CASCADE, related_name='student_discounts', null=True, blank=True)
    discount_type = models.CharField(max_length=10, choices=DiscountType.choices)
    value = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    reason = models.CharField(max_length=255)
    valid_from = models.DateField()
    valid_until = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ['-created_at']

    def clean(self):
        super().clean()
        # Validate discount target based on scope
        if self.scope == self.Scope.FEE_TYPE and not self.fee_type:
            raise ValidationError({'fee_type': 'Fee type is required when scope is "Fee Type".'})
        if self.scope == self.Scope.FEE_STRUCTURE and not self.fee_structure:
            raise ValidationError({'fee_structure': 'Fee structure is required when scope is "Fee Structure".'})
        if self.scope == self.Scope.ALL:
            if self.fee_type or self.fee_structure:
                raise ValidationError({'fee_type': 'Fee type and fee structure must be empty when scope is "All Eligible Fees".'})
        
        # Validate percentage limits
        if self.discount_type == self.DiscountType.PERCENTAGE:
            if self.value > 100:
                raise ValidationError({'value': 'Percentage discount cannot exceed 100%.'})
        
        # Validate date ranges
        if self.valid_until and self.valid_from and self.valid_until < self.valid_from:
            raise ValidationError({'valid_until': 'Valid until date must be on or after valid from date.'})
        
        # Ensure discount targets belong to student's school
        student_school = self.student.school if self.student else None
        if student_school:
            if self.fee_type and self.fee_type.school != student_school:
                raise ValidationError({'fee_type': 'Fee type must belong to the student\'s school.'})
            if self.fee_structure and self.fee_structure.school != student_school:
                raise ValidationError({'fee_structure': 'Fee structure must belong to the student\'s school.'})

    def __str__(self):
        if self.scope == self.Scope.FEE_STRUCTURE and self.fee_structure:
            scope_desc = str(self.fee_structure)
        elif self.scope == self.Scope.FEE_TYPE and self.fee_type:
            scope_desc = self.fee_type.name
        else:
            scope_desc = 'All Eligible Fees'
        return f"{self.student} - {scope_desc} - {self.value} {self.get_discount_type_display()}"


class Invoice(models.Model):
    class Status(models.TextChoices):
        UNPAID = 'unpaid', 'Unpaid'
        PARTIAL = 'partial', 'Partially Paid'
        PAID = 'paid', 'Paid'
        OVERDUE = 'overdue', 'Overdue'
        CANCELLED = 'cancelled', 'Cancelled'

    student = models.ForeignKey('students.Student', on_delete=models.PROTECT, related_name='invoices')
    enrollment = models.ForeignKey(Enrollment, on_delete=models.PROTECT, related_name='invoices')
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='invoices')
    session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT, related_name='invoices')
    term = models.ForeignKey(Term, on_delete=models.PROTECT, related_name='invoices')

    original_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    adjusted_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.UNPAID)
    due_date = models.DateField()
    issued_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-issued_at']

    def clean(self):
        super().clean()
        if self.adjusted_amount < 0:
            raise ValidationError({'adjusted_amount': 'Adjusted amount cannot be negative.'})
        if self.amount_paid < 0:
            raise ValidationError({'amount_paid': 'Amount paid cannot be negative.'})
        if self.amount_paid > self.adjusted_amount:
            raise ValidationError({'amount_paid': 'Amount paid cannot exceed adjusted amount.'})
        if self.balance != (self.adjusted_amount - self.amount_paid):
            raise ValidationError({'balance': 'Balance must equal adjusted amount minus amount paid.'})

    def __str__(self):
        return f"Invoice {self.id} - {self.student} ({self.session} {self.term})"


class InvoiceLineItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='line_items')
    enrollment = models.ForeignKey(Enrollment, on_delete=models.PROTECT, related_name='invoice_line_items')
    fee_structure = models.ForeignKey(FeeStructure, on_delete=models.PROTECT, related_name='invoice_line_items')
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    net_amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])

    class Meta:
        unique_together = [
            ('invoice', 'fee_structure'),
            ('enrollment', 'fee_structure'),
        ]
        ordering = ['invoice', 'fee_structure']

    def clean(self):
        super().clean()
        if self.invoice and self.fee_structure:
            # Ensure fee_structure belongs to same school as invoice
            if self.fee_structure.school != self.invoice.school:
                raise ValidationError({'fee_structure': 'Fee structure must belong to the same school as the invoice.'})
            # Ensure fee_structure matches invoice's enrollment class/session/term
            if self.fee_structure.class_assigned != self.invoice.enrollment.class_assigned:
                raise ValidationError({'fee_structure': 'Fee structure class must match enrollment class.'})
            if self.fee_structure.session != self.invoice.session:
                raise ValidationError({'fee_structure': 'Fee structure session must match invoice session.'})
            if self.fee_structure.term != self.invoice.term:
                raise ValidationError({'fee_structure': 'Fee structure term must match invoice term.'})
        
        if self.enrollment and self.fee_structure:
            # Ensure fee_structure matches enrollment
            if self.fee_structure.class_assigned != self.enrollment.class_assigned:
                raise ValidationError({'fee_structure': 'Fee structure class must match enrollment class.'})
            if self.fee_structure.session != self.enrollment.session:
                raise ValidationError({'fee_structure': 'Fee structure session must match enrollment session.'})
            if self.fee_structure.term != self.enrollment.term:
                raise ValidationError({'fee_structure': 'Fee structure term must match enrollment term.'})
        
        if self.net_amount != (self.amount - self.discount_amount):
            raise ValidationError({'net_amount': 'Net amount must equal amount minus discount amount.'})

    def __str__(self):
        return f"{self.invoice} - {self.fee_structure.fee_type.name}: ₦{self.net_amount}"


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = 'cash', 'Cash'
        BANK_TRANSFER = 'bank_transfer', 'Bank Transfer'
        POS = 'pos', 'POS/Card'

    class Status(models.TextChoices):
        COMPLETED = 'completed', 'Completed'
        VOIDED = 'voided', 'Voided'

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name='payments')
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    payment_method = models.CharField(max_length=20, choices=Method.choices)
    reference = models.CharField(max_length=100, blank=True)
    receipt_number = models.CharField(max_length=50)
    paid_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.COMPLETED)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    voided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='voided_payments')
    voided_at = models.DateTimeField(null=True, blank=True)
    void_reason = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('school', 'receipt_number')
        ordering = ['-paid_at']

    def clean(self):
        super().clean()
        if self.amount <= 0:
            raise ValidationError({'amount': 'Payment amount must be positive.'})
        if self.invoice and self.amount > self.invoice.balance:
            raise ValidationError({'amount': 'Payment amount cannot exceed invoice balance.'})
        if self.status == self.Status.VOIDED:
            if not self.voided_by:
                raise ValidationError({'voided_by': 'Voided payment must have a voided_by user.'})
            if not self.voided_at:
                raise ValidationError({'voided_at': 'Voided payment must have a voided_at timestamp.'})
            if not self.void_reason:
                raise ValidationError({'void_reason': 'Voided payment must have a void reason.'})

    def __str__(self):
        return f"Receipt {self.receipt_number} - {self.invoice.student} - ₦{self.amount}"
    

class SchemeTopic(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='scheme_topics')
    term = models.ForeignKey(Term, on_delete=models.CASCADE, related_name='scheme_topics')
    class_assigned = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='scheme_topics')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='scheme_topics')
    week_number = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(20)])
    title = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['week_number', 'id']
        unique_together = ('term', 'class_assigned', 'subject', 'title')

    def __str__(self):
        return f"Week {self.week_number}: {self.title} ({self.subject} - {self.class_assigned})"


class LessonLog(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='lesson_logs')
    term = models.ForeignKey(Term, on_delete=models.CASCADE, related_name='lesson_logs')
    teacher = models.ForeignKey('staff.Teacher', on_delete=models.SET_NULL, null=True, related_name='lesson_logs')
    class_assigned = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='lesson_logs')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='lesson_logs')
    # Empty means the lesson was taught outside the timetable.
    timetable_entry = models.ForeignKey(
        TimetableEntry, on_delete=models.SET_NULL, null=True, blank=True, related_name='lesson_logs'
    )
    topic = models.ForeignKey(
        SchemeTopic, on_delete=models.SET_NULL, null=True, blank=True, related_name='lesson_logs'
    )
    topic_note = models.CharField(max_length=200, blank=True)
    date = models.DateField()
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)
    logged_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-started_at']
        constraints = [
            models.UniqueConstraint(
                fields=['timetable_entry', 'date'],
                condition=models.Q(timetable_entry__isnull=False),
                name='one_log_per_slot_per_day',
            ),
        ]

    def __str__(self):
        return f"{self.subject} - {self.class_assigned} on {self.date}"