from django.utils import timezone
from rest_framework import serializers
from .models import (
    AcademicLevel, AcademicSession, Term, Class, Subject,
    Enrollment, Result, Attendance, TimetableEntry,
    FeeType, FeeStructure, StudentDiscount, Invoice, InvoiceLineItem, Payment,
)
from accounts.utils import get_target_school


def _get_school_from_context(serializer):
    request = serializer.context.get('request')
    if request:
        return get_target_school(request)
    return None


class AcademicLevelSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicLevel
        fields = '__all__'
        read_only_fields = ['school']


class AcademicSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicSession
        fields = '__all__'
        read_only_fields = ['school']


class TermSerializer(serializers.ModelSerializer):
    class Meta:
        model = Term
        fields = '__all__'

    def validate_session(self, value):
        school = _get_school_from_context(self)
        if school and value.school != school:
            raise serializers.ValidationError("Session must belong to your school.")
        return value


class ClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = Class
        fields = '__all__'
        read_only_fields = ['school']

    def validate_level(self, value):
        school = _get_school_from_context(self)
        if school and value.school != school:
            raise serializers.ValidationError("Academic level must belong to your school.")
        return value


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = '__all__'
        read_only_fields = ['school']


class EnrollmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Enrollment
        fields = '__all__'

    def validate_student(self, value):
        school = _get_school_from_context(self)
        if school and value.school != school:
            raise serializers.ValidationError("Student must belong to your school.")
        return value

    def validate_class_assigned(self, value):
        school = _get_school_from_context(self)
        if school and value.school != school:
            raise serializers.ValidationError("Class must belong to your school.")
        return value

    def validate_session(self, value):
        school = _get_school_from_context(self)
        if school and value.school != school:
            raise serializers.ValidationError("Session must belong to your school.")
        return value

    def validate_term(self, value):
        school = _get_school_from_context(self)
        if school and value.session.school != school:
            raise serializers.ValidationError("Term must belong to your school.")
        return value


class ResultSerializer(serializers.ModelSerializer):
    total_score = serializers.ReadOnlyField()
    student_username = serializers.CharField(source='student.user.username', read_only=True)
    subject_name = serializers.CharField(source='subject.name', read_only=True)

    class Meta:
        model = Result
        fields = '__all__'

    def validate_student(self, value):
        school = _get_school_from_context(self)
        if school and value.school != school:
            raise serializers.ValidationError("Student must belong to your school.")
        return value

    def validate_subject(self, value):
        school = _get_school_from_context(self)
        if school and value.school != school:
            raise serializers.ValidationError("Subject must belong to your school.")
        return value

    def validate_term(self, value):
        school = _get_school_from_context(self)
        if school and value.session.school != school:
            raise serializers.ValidationError("Term must belong to your school.")
        return value


class AttendanceSerializer(serializers.ModelSerializer):
    student_username = serializers.CharField(source='student.user.username', read_only=True)

    class Meta:
        model = Attendance
        fields = '__all__'

    def validate_student(self, value):
        school = _get_school_from_context(self)
        if school and value.school != school:
            raise serializers.ValidationError("Student must belong to your school.")
        return value

    def validate_class_assigned(self, value):
        school = _get_school_from_context(self)
        if school and value.school != school:
            raise serializers.ValidationError("Class must belong to your school.")
        return value


class TimetableEntrySerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source='subject.name', read_only=True)
    class_name = serializers.CharField(source='class_assigned.name', read_only=True)
    teacher_username = serializers.CharField(source='teacher.user.username', read_only=True, default=None)

    class Meta:
        model = TimetableEntry
        fields = '__all__'
        read_only_fields = ['school']

    def validate_class_assigned(self, value):
        school = _get_school_from_context(self)
        if school and value.school != school:
            raise serializers.ValidationError("Class must belong to your school.")
        return value

    def validate_subject(self, value):
        school = _get_school_from_context(self)
        if school and value.school != school:
            raise serializers.ValidationError("Subject must belong to your school.")
        return value

    def validate_teacher(self, value):
        if value is None:
            return value
        school = _get_school_from_context(self)
        if school and value.school != school:
            raise serializers.ValidationError("Teacher must belong to your school.")
        return value


class FeeTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeeType
        fields = '__all__'
        read_only_fields = ['school', 'created_at']

    def validate_name(self, value):
        school = _get_school_from_context(self)
        if school and FeeType.objects.filter(school=school, name__iexact=value).exists():
            if self.instance is None or self.instance.name.lower() != value.lower():
                raise serializers.ValidationError("Fee type with this name already exists for your school.")
        return value


class FeeStructureSerializer(serializers.ModelSerializer):
    fee_type_name = serializers.CharField(source='fee_type.name', read_only=True)
    class_name = serializers.CharField(source='class_assigned.name', read_only=True)
    session_name = serializers.CharField(source='session.name', read_only=True)
    term_name = serializers.CharField(source='term.name', read_only=True)

    class Meta:
        model = FeeStructure
        fields = '__all__'
        read_only_fields = ['school', 'created_at']

    def validate(self, attrs):
        school = _get_school_from_context(self)
        if not school:
            return attrs

        class_assigned = attrs.get('class_assigned', getattr(self.instance, 'class_assigned', None))
        session = attrs.get('session', getattr(self.instance, 'session', None))
        term = attrs.get('term', getattr(self.instance, 'term', None))
        fee_type = attrs.get('fee_type', getattr(self.instance, 'fee_type', None))

        if class_assigned and class_assigned.school != school:
            raise serializers.ValidationError({'class_assigned': 'Class must belong to your school.'})
        if session and session.school != school:
            raise serializers.ValidationError({'session': 'Academic session must belong to your school.'})
        if term and term.session and term.session.school != school:
            raise serializers.ValidationError({'term': 'Term must belong to your school.'})
        if fee_type and fee_type.school != school:
            raise serializers.ValidationError({'fee_type': 'Fee type must belong to your school.'})

        return attrs

    def validate_amount(self, value):
        if value < 0:
            raise serializers.ValidationError("Amount cannot be negative.")
        return value


class StudentDiscountSerializer(serializers.ModelSerializer):
    fee_type_name = serializers.CharField(source='fee_type.name', read_only=True)
    fee_structure_name = serializers.CharField(source='fee_structure.__str__', read_only=True)
    student_name = serializers.CharField(source='student.__str__', read_only=True)

    class Meta:
        model = StudentDiscount
        fields = '__all__'
        read_only_fields = ['created_at', 'created_by']

    def validate(self, attrs):
        scope = attrs.get('scope', getattr(self.instance, 'scope', None))
        fee_type = attrs.get('fee_type', getattr(self.instance, 'fee_type', None))
        fee_structure = attrs.get('fee_structure', getattr(self.instance, 'fee_structure', None))
        discount_type = attrs.get('discount_type', getattr(self.instance, 'discount_type', None))
        value = attrs.get('value', getattr(self.instance, 'value', None))
        valid_from = attrs.get('valid_from', getattr(self.instance, 'valid_from', None))
        valid_until = attrs.get('valid_until', getattr(self.instance, 'valid_until', None))

        school = _get_school_from_context(self)
        student = attrs.get('student', getattr(self.instance, 'student', None))

        # Validate scope requirements
        if scope == StudentDiscount.Scope.FEE_TYPE and not fee_type:
            raise serializers.ValidationError({'fee_type': 'Fee type is required when scope is "Fee Type".'})
        if scope == StudentDiscount.Scope.FEE_STRUCTURE and not fee_structure:
            raise serializers.ValidationError({'fee_structure': 'Fee structure is required when scope is "Fee Structure".'})
        if scope == StudentDiscount.Scope.ALL:
            if fee_type or fee_structure:
                raise serializers.ValidationError({'fee_type': 'Fee type and fee structure must be empty when scope is "All Eligible Fees".'})

        # Validate percentage limits
        if discount_type == StudentDiscount.DiscountType.PERCENTAGE:
            if value is not None and value > 100:
                raise serializers.ValidationError({'value': 'Percentage discount cannot exceed 100%.'})

        # Validate date ranges
        if valid_from and valid_until and valid_until < valid_from:
            raise serializers.ValidationError({'valid_until': 'Valid until date must be on or after valid from date.'})

        # Ensure discount targets belong to student's school
        if school and student:
            student_school = student.school
            if student_school != school:
                raise serializers.ValidationError({'student': 'Student must belong to your school.'})
            if fee_type and fee_type.school != student_school:
                raise serializers.ValidationError({'fee_type': 'Fee type must belong to the student\'s school.'})
            if fee_structure and fee_structure.school != student_school:
                raise serializers.ValidationError({'fee_structure': 'Fee structure must belong to the student\'s school.'})

        return attrs


class InvoiceLineItemSerializer(serializers.ModelSerializer):
    fee_type_name = serializers.CharField(source='fee_structure.fee_type.name', read_only=True)
    class_name = serializers.CharField(source='fee_structure.class_assigned.name', read_only=True)
    subject_name = serializers.CharField(source='fee_structure.subject.name', read_only=True)

    class Meta:
        model = InvoiceLineItem
        fields = '__all__'
        read_only_fields = ['net_amount']

    def validate(self, attrs):
        invoice = attrs.get('invoice', getattr(self.instance, 'invoice', None))
        fee_structure = attrs.get('fee_structure', getattr(self.instance, 'fee_structure', None))
        enrollment = attrs.get('enrollment', getattr(self.instance, 'enrollment', None))

        if invoice and fee_structure:
            if fee_structure.school != invoice.school:
                raise serializers.ValidationError({'fee_structure': 'Fee structure must belong to the same school as the invoice.'})
            if fee_structure.class_assigned != invoice.enrollment.class_assigned:
                raise serializers.ValidationError({'fee_structure': 'Fee structure class must match enrollment class.'})
            if fee_structure.session != invoice.session:
                raise serializers.ValidationError({'fee_structure': 'Fee structure session must match invoice session.'})
            if fee_structure.term != invoice.term:
                raise serializers.ValidationError({'fee_structure': 'Fee structure term must match invoice term.'})

        if enrollment and fee_structure:
            if fee_structure.class_assigned != enrollment.class_assigned:
                raise serializers.ValidationError({'fee_structure': 'Fee structure class must match enrollment class.'})
            if fee_structure.session != enrollment.session:
                raise serializers.ValidationError({'fee_structure': 'Fee structure session must match enrollment session.'})
            if fee_structure.term != enrollment.term:
                raise serializers.ValidationError({'fee_structure': 'Fee structure term must match enrollment term.'})

        amount = attrs.get('amount', getattr(self.instance, 'amount', None))
        discount_amount = attrs.get('discount_amount', getattr(self.instance, 'discount_amount', 0))
        net_amount = attrs.get('net_amount', getattr(self.instance, 'net_amount', None))

        if amount is not None and discount_amount is not None and net_amount is not None:
            if net_amount != (amount - discount_amount):
                raise serializers.ValidationError({'net_amount': 'Net amount must equal amount minus discount amount.'})

        return attrs

    def validate_amount(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Amount cannot be negative.")
        return value

    def validate_discount_amount(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Discount amount cannot be negative.")
        return value


class InvoiceSerializer(serializers.ModelSerializer):
    line_items = InvoiceLineItemSerializer(many=True, read_only=True)
    student_name = serializers.CharField(source='student.__str__', read_only=True)
    is_overdue = serializers.SerializerMethodField()

    def get_is_overdue(self, obj):
        return (
            obj.status in (Invoice.Status.UNPAID, Invoice.Status.PARTIAL)
            and obj.due_date is not None
            and obj.due_date < timezone.now().date()
        )
    enrollment_str = serializers.CharField(source='enrollment.__str__', read_only=True)

    class Meta:
        model = Invoice
        fields = '__all__'
        read_only_fields = [
                'school', 'issued_at', 'closed_at',
                'original_amount', 'discount_amount', 'adjusted_amount',
                'amount_paid', 'balance', 'status',
                'student', 'enrollment', 'session', 'term',
        ]

    def validate(self, attrs):
        school = _get_school_from_context(self)
        if not school:
            return attrs

        student = attrs.get('student', getattr(self.instance, 'student', None))
        enrollment = attrs.get('enrollment', getattr(self.instance, 'enrollment', None))
        session = attrs.get('session', getattr(self.instance, 'session', None))
        term = attrs.get('term', getattr(self.instance, 'term', None))

        if student and student.school != school:
            raise serializers.ValidationError({'student': 'Student must belong to your school.'})
        if enrollment and enrollment.student.school != school:
            raise serializers.ValidationError({'enrollment': 'Enrollment must belong to your school.'})
        if session and session.school != school:
            raise serializers.ValidationError({'session': 'Session must belong to your school.'})
        if term and term.session and term.session.school != school:
            raise serializers.ValidationError({'term': 'Term must belong to your school.'})

        # Validate arithmetic invariants if fields are being updated
        original_amount = attrs.get('original_amount', getattr(self.instance, 'original_amount', None))
        discount_amount = attrs.get('discount_amount', getattr(self.instance, 'discount_amount', None))
        adjusted_amount = attrs.get('adjusted_amount', getattr(self.instance, 'adjusted_amount', None))
        amount_paid = attrs.get('amount_paid', getattr(self.instance, 'amount_paid', None))
        balance = attrs.get('balance', getattr(self.instance, 'balance', None))

        # Note: These fields are read-only, but validate if somehow passed
        if adjusted_amount is not None and adjusted_amount < 0:
            raise serializers.ValidationError({'adjusted_amount': 'Adjusted amount cannot be negative.'})
        if amount_paid is not None and amount_paid < 0:
            raise serializers.ValidationError({'amount_paid': 'Amount paid cannot be negative.'})
        if amount_paid is not None and adjusted_amount is not None and amount_paid > adjusted_amount:
            raise serializers.ValidationError({'amount_paid': 'Amount paid cannot exceed adjusted amount.'})
        if balance is not None and adjusted_amount is not None and amount_paid is not None:
            if balance != (adjusted_amount - amount_paid):
                raise serializers.ValidationError({'balance': 'Balance must equal adjusted amount minus amount paid.'})

        return attrs


class PaymentSerializer(serializers.ModelSerializer):
    invoice_str = serializers.CharField(source='invoice.__str__', read_only=True)
    recorded_by_name = serializers.CharField(source='recorded_by', read_only=True)
    voided_by_name = serializers.CharField(source='voided_by', read_only=True)

    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = [
            'school', 'created_at', 'recorded_by',
               'status', 'receipt_number',
            'voided_by', 'voided_at', 'void_reason',
        ]

    def validate(self, attrs):
        school = _get_school_from_context(self)
        if not school:
            return attrs

        invoice = attrs.get('invoice', getattr(self.instance, 'invoice', None))
        amount = attrs.get('amount', getattr(self.instance, 'amount', None))
        status = attrs.get('status', getattr(self.instance, 'status', None))
        voided_by = attrs.get('voided_by', getattr(self.instance, 'voided_by', None))
        voided_at = attrs.get('voided_at', getattr(self.instance, 'voided_at', None))
        void_reason = attrs.get('void_reason', getattr(self.instance, 'void_reason', None))

        if invoice and invoice.school != school:
            raise serializers.ValidationError({'invoice': 'Invoice must belong to your school.'})

        if amount is not None:
            if amount <= 0:
                raise serializers.ValidationError({'amount': 'Payment amount must be positive.'})
            if invoice and amount > invoice.balance:
                raise serializers.ValidationError({'amount': 'Payment amount cannot exceed invoice balance.'})

        if status == Payment.Status.VOIDED:
            if not voided_by:
                raise serializers.ValidationError({'voided_by': 'Voided payment must have a voided_by user.'})
            if not attrs.get('voided_at', getattr(self.instance, 'voided_at', None)):
                raise serializers.ValidationError({'voided_at': 'Voided payment must have a voided_at timestamp.'})
            if not attrs.get('void_reason', getattr(self.instance, 'void_reason', '')):
                raise serializers.ValidationError({'void_reason': 'Voided payment must have a void reason.'})

        # Validate receipt number uniqueness per school
        receipt_number = attrs.get('receipt_number', getattr(self.instance, 'receipt_number', None))
        if receipt_number and school:
            qs = Payment.objects.filter(school=school, receipt_number=receipt_number)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({'receipt_number': 'Receipt number must be unique per school.'})

        return attrs

    def validate_amount(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Payment amount must be positive.")
        return value