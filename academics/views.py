from django.utils.dateparse import parse_date
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError, MethodNotAllowed
from rest_framework.permissions import BasePermission, SAFE_METHODS
from django.db import transaction
from django.db.models import Sum, Q
from django.utils import timezone
from django.shortcuts import get_object_or_404
from decimal import Decimal
from .models import (
    AcademicLevel, AcademicSession, Term, Class, Subject,
    Enrollment, Result, Attendance, TimetableEntry,
    FeeType, FeeStructure, StudentDiscount, Invoice, InvoiceLineItem, Payment,
)
from students.models import Student
from .serializers import (
    AcademicLevelSerializer, AcademicSessionSerializer,
    TermSerializer, ClassSerializer, SubjectSerializer,
    EnrollmentSerializer, ResultSerializer, AttendanceSerializer,
    TimetableEntrySerializer,
    FeeTypeSerializer, FeeStructureSerializer, StudentDiscountSerializer,
    InvoiceSerializer, InvoiceLineItemSerializer, PaymentSerializer,
)
from accounts.permissions import IsSchoolAdminOrReadOnly, IsTeacherOrAdminOrReadOnly
from accounts.utils import get_target_school


class IsSchoolAdminOrOwnerReadOnly(BasePermission):
    """
    Read access for authenticated users within their school.
    Write access for SUPER_ADMIN and SCHOOL_ADMIN (own school only).
    Object-level: Students see own invoices, Parents see children's invoices.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return user.role in [user.Role.SUPER_ADMIN, user.Role.SCHOOL_ADMIN]

    def has_object_permission(self, request, view, obj):
        user = request.user
        if request.method in SAFE_METHODS:
            if user.role == user.Role.STUDENT:
                return getattr(obj, 'student', None) and obj.student.user == user
            if user.role == user.Role.PARENT:
                return getattr(obj, 'student', None) and obj.student.parent == user
            if user.role == user.Role.TEACHER:
                return getattr(obj, 'school', None) == user.school
            return True
        if user.role == user.Role.SUPER_ADMIN:
            return True
        if user.role == user.Role.SCHOOL_ADMIN:
            return getattr(obj, 'school', None) == user.school
        return False


class CanRecordPayment(BasePermission):
    """
    Reading: any signed-in user (the queryset decides what they can see).
    Recording or voiding payments: School Admin and Super Admin only.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return user.role in [user.Role.SUPER_ADMIN, user.Role.SCHOOL_ADMIN]

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role == user.Role.SUPER_ADMIN:
            return True
        if user.role == user.Role.SCHOOL_ADMIN:
            return getattr(obj, 'school', None) == user.school
        if request.method in SAFE_METHODS:
            if user.role == user.Role.STUDENT:
                return obj.invoice.student.user == user
            if user.role == user.Role.PARENT:
                return obj.invoice.student.parent == user
        return False


class AcademicLevelViewSet(viewsets.ModelViewSet):
    serializer_class = AcademicLevelSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return AcademicLevel.objects.all()
        return AcademicLevel.objects.filter(school=user.school)

    def perform_create(self, serializer):
        serializer.save(school=get_target_school(self.request))


class AcademicSessionViewSet(viewsets.ModelViewSet):
    serializer_class = AcademicSessionSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return AcademicSession.objects.all()
        return AcademicSession.objects.filter(school=user.school)

    def perform_create(self, serializer):
        serializer.save(school=get_target_school(self.request))


class TermViewSet(viewsets.ModelViewSet):
    serializer_class = TermSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Term.objects.all()
        return Term.objects.filter(session__school=user.school)


class ClassViewSet(viewsets.ModelViewSet):
    serializer_class = ClassSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Class.objects.all()
        return Class.objects.filter(school=user.school)

    def perform_create(self, serializer):
        serializer.save(school=get_target_school(self.request))


class SubjectViewSet(viewsets.ModelViewSet):
    serializer_class = SubjectSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Subject.objects.all()
        return Subject.objects.filter(school=user.school)

    def perform_create(self, serializer):
        serializer.save(school=get_target_school(self.request))


class EnrollmentViewSet(viewsets.ModelViewSet):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Enrollment.objects.all()
        if user.role == user.Role.STUDENT:
            return Enrollment.objects.filter(student__user=user)
        if user.role == user.Role.PARENT:
            return Enrollment.objects.filter(student__parent=user)
        return Enrollment.objects.filter(student__school=user.school)


from rest_framework.exceptions import PermissionDenied as DRFPermissionDenied
from .teacher_scope import can_manage_attendance, can_manage_scores

class ResultViewSet(viewsets.ModelViewSet):
    serializer_class = ResultSerializer
    permission_classes = [IsTeacherOrAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Result.objects.all()
        if user.role == user.Role.STUDENT:
            return Result.objects.filter(student__user=user)
        if user.role == user.Role.PARENT:
            return Result.objects.filter(student__parent=user)
        return Result.objects.filter(student__school=user.school)

    def _check_scores(self, student, subject, term):
        if not can_manage_scores(self.request.user, student, subject, term):
            raise DRFPermissionDenied('You can only change scores for subjects you teach in your own classes.')

    def perform_create(self, serializer):
        data = serializer.validated_data
        self._check_scores(data['student'], data['subject'], data.get('term'))
        serializer.save()

    def perform_update(self, serializer):
        old = serializer.instance
        self._check_scores(old.student, old.subject, old.term)
        data = serializer.validated_data
        self._check_scores(
            data.get('student', old.student), data.get('subject', old.subject), data.get('term', old.term)
        )
        serializer.save()

    def perform_destroy(self, instance):
        self._check_scores(instance.student, instance.subject, instance.term)
        instance.delete()


class AttendanceViewSet(viewsets.ModelViewSet):
    serializer_class = AttendanceSerializer
    permission_classes = [IsTeacherOrAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            queryset = Attendance.objects.all()
        elif user.role == user.Role.STUDENT:
            queryset = Attendance.objects.filter(student__user=user)
        elif user.role == user.Role.PARENT:
            queryset = Attendance.objects.filter(student__parent=user)
        else:
            queryset = Attendance.objects.filter(student__school=user.school)

        # Optional filters from the address, for example:
        # /api/attendance/?class_assigned=2&date=2026-11-09&student=4
        params = self.request.query_params

        class_id = params.get('class_assigned')
        if class_id:
            if not class_id.isdigit():
                raise DRFValidationError({'class_assigned': 'Must be a number.'})
            queryset = queryset.filter(class_assigned_id=int(class_id))

        student_id = params.get('student')
        if student_id:
            if not student_id.isdigit():
                raise DRFValidationError({'student': 'Must be a number.'})
            queryset = queryset.filter(student_id=int(student_id))

        date_text = params.get('date')
        if date_text:
            try:
                parsed = parse_date(date_text)
            except ValueError:
                parsed = None
            if parsed is None:
                raise DRFValidationError({'date': 'Use the format YYYY-MM-DD.'})
            queryset = queryset.filter(date=parsed)

        return queryset.order_by('-date', 'student_id')

    def _check_attendance(self, student, class_obj):
        if not can_manage_attendance(self.request.user, student, class_obj):
            raise DRFPermissionDenied('You can only change attendance for classes you teach.')

    def perform_create(self, serializer):
        data = serializer.validated_data
        self._check_attendance(data['student'], data['class_assigned'])
        serializer.save()

    def perform_update(self, serializer):
        old = serializer.instance
        self._check_attendance(old.student, old.class_assigned)
        data = serializer.validated_data
        self._check_attendance(
            data.get('student', old.student), data.get('class_assigned', old.class_assigned)
        )
        serializer.save()

    def perform_destroy(self, instance):
        self._check_attendance(instance.student, instance.class_assigned)
        instance.delete()

class TimetableEntryViewSet(viewsets.ModelViewSet):
    serializer_class = TimetableEntrySerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return TimetableEntry.objects.all()
        if user.role == user.Role.STUDENT:
            try:
                student = user.student_profile
                active_session = AcademicSession.objects.filter(school=user.school, is_active=True).first()
                active_term = Term.objects.filter(session=active_session, is_active=True).first() if active_session else None
                if active_session and active_term:
                    enrollment = Enrollment.objects.filter(
                        student=student, session=active_session, term=active_term
                    ).first()
                    if enrollment:
                        return TimetableEntry.objects.filter(
                            class_assigned=enrollment.class_assigned,
                            school=user.school
                        )
            except Student.DoesNotExist:
                pass
            return TimetableEntry.objects.none()
        return TimetableEntry.objects.filter(school=user.school)

    def perform_create(self, serializer):
        serializer.save(school=get_target_school(self.request))

    def perform_update(self, serializer):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            serializer.save()
            return
        if user.role == user.Role.SCHOOL_ADMIN and serializer.instance.school == user.school:
            serializer.save()
            return
        raise PermissionDenied("You can only modify timetable entries for your school.")

    def perform_destroy(self, instance):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            instance.delete()
            return
        if user.role == user.Role.SCHOOL_ADMIN and instance.school == user.school:
            instance.delete()
            return
        raise PermissionDenied("You can only delete timetable entries for your school.")


class FeeTypeViewSet(viewsets.ModelViewSet):
    serializer_class = FeeTypeSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return FeeType.objects.all()
        if user.role == user.Role.TEACHER:
            return FeeType.objects.none()
        return FeeType.objects.filter(school=user.school)

    def perform_create(self, serializer):
        serializer.save(school=get_target_school(self.request))


class FeeStructureViewSet(viewsets.ModelViewSet):
    serializer_class = FeeStructureSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return FeeStructure.objects.all()
        if user.role == user.Role.TEACHER:
            return FeeStructure.objects.none()
        return FeeStructure.objects.filter(school=user.school)

    def perform_create(self, serializer):
        serializer.save(school=get_target_school(self.request))


class StudentDiscountViewSet(viewsets.ModelViewSet):
    serializer_class = StudentDiscountSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return StudentDiscount.objects.all()
        if user.role == user.Role.SCHOOL_ADMIN:
            return StudentDiscount.objects.filter(student__school=user.school)
        return StudentDiscount.objects.none()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class InvoiceViewSet(viewsets.ModelViewSet):
    serializer_class = InvoiceSerializer
    permission_classes = [IsSchoolAdminOrOwnerReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Invoice.objects.all()
        if user.role == user.Role.SCHOOL_ADMIN:
            return Invoice.objects.filter(school=user.school)
        if user.role == user.Role.STUDENT:
            return Invoice.objects.filter(student__user=user)
        if user.role == user.Role.PARENT:
            return Invoice.objects.filter(student__parent=user)

        return Invoice.objects.none()

    def create(self, request, *args, **kwargs):
        raise MethodNotAllowed('POST', detail="Invoices are created with the generate action.")

    @action(detail=False, methods=['post'], url_path='generate/(?P<enrollment_id>[0-9]+)')
    def generate_invoice(self, request, enrollment_id=None):
        enrollment = get_object_or_404(Enrollment, pk=enrollment_id)
        school = get_target_school(request)

        if enrollment.student.school != school:
            raise PermissionDenied("Enrollment not in your school.")

        with transaction.atomic():
            enrollment = Enrollment.objects.select_for_update().get(pk=enrollment.pk)

            existing = Invoice.objects.select_for_update().filter(
                enrollment=enrollment,
                session=enrollment.session,
                term=enrollment.term
            ).first()
            if existing:
                raise ValidationError("Invoice already exists for this enrollment and billing period.")

            fee_structures = FeeStructure.objects.filter(
                class_assigned=enrollment.class_assigned,
                session=enrollment.session,
                term=enrollment.term,
                is_active=True
            )

            if not fee_structures.exists():
                raise ValidationError("No active fee structures for this enrollment.")

            invoice = Invoice.objects.create(
                student=enrollment.student,
                enrollment=enrollment,
                school=school,
                session=enrollment.session,
                term=enrollment.term,
                due_date=timezone.now().date() + timezone.timedelta(days=30),
            )

            total_original = Decimal('0')
            total_discount = Decimal('0')

            for fs in fee_structures:
                amount = fs.amount
                discount = Decimal('0')

                discounts = StudentDiscount.objects.filter(
                    student=enrollment.student,
                    is_active=True,
                    valid_from__lte=timezone.now().date(),
                ).filter(
                    Q(valid_until__isnull=True) | Q(valid_until__gte=timezone.now().date())
                ).filter(
                    Q(scope=StudentDiscount.Scope.ALL) |
                    Q(scope=StudentDiscount.Scope.FEE_TYPE, fee_type=fs.fee_type) |
                    Q(scope=StudentDiscount.Scope.FEE_STRUCTURE, fee_structure=fs)
                ).filter(
                    Q(fee_type__school=school) | Q(fee_type__isnull=True),
                    Q(fee_structure__school=school) | Q(fee_structure__isnull=True)
                )

                max_discount = Decimal('0')
                for disc in discounts:
                    if disc.discount_type == StudentDiscount.DiscountType.PERCENTAGE:
                        disc_amount = (amount * disc.value / Decimal('100')).quantize(Decimal('0.01'))
                    else:
                        disc_amount = min(disc.value, amount)
                    if disc_amount > max_discount:
                        max_discount = disc_amount

                discount = min(max_discount, amount)
                net = amount - discount

                InvoiceLineItem.objects.create(
                    invoice=invoice,
                    enrollment=enrollment,
                    fee_structure=fs,
                    amount=amount,
                    discount_amount=discount,
                    net_amount=net,
                )
                total_original += amount
                total_discount += discount

            invoice.original_amount = total_original
            invoice.discount_amount = total_discount
            invoice.adjusted_amount = total_original - total_discount
            invoice.balance = invoice.adjusted_amount

            # Due date = the earliest due date among the fees on this invoice
            fee_due_dates = [fs.due_date for fs in fee_structures if fs.due_date]
            if fee_due_dates:
                invoice.due_date = min(fee_due_dates)
            else:
                invoice.due_date = timezone.now().date() + timezone.timedelta(days=30)
            invoice.save()

            return Response(InvoiceSerializer(invoice).data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        """Prevent modification of paid or partially paid invoices."""
        if serializer.instance.status in [Invoice.Status.PAID, Invoice.Status.PARTIAL]:
            raise PermissionDenied("Cannot modify paid or partially paid invoices.")
        serializer.save()

    def perform_destroy(self, instance):
        """Prevent deletion of paid or partially paid invoices."""
        if instance.status in [Invoice.Status.PAID, Invoice.Status.PARTIAL]:
            raise PermissionDenied("Cannot delete paid or partially paid invoices.")
        instance.delete()


class InvoiceLineItemViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = InvoiceLineItemSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return InvoiceLineItem.objects.all()
        if user.role == user.Role.SCHOOL_ADMIN:
            return InvoiceLineItem.objects.filter(invoice__school=user.school)
        if user.role == user.Role.STUDENT:
            return InvoiceLineItem.objects.filter(invoice__student__user=user)
        if user.role == user.Role.PARENT:
            return InvoiceLineItem.objects.filter(invoice__student__parent=user)
        return InvoiceLineItem.objects.none()


class PaymentViewSet(viewsets.ModelViewSet):
    serializer_class = PaymentSerializer
    permission_classes = [IsSchoolAdminOrReadOnly, CanRecordPayment]
    http_method_names = ['get', 'post', 'head', 'options']
    lookup_field = 'pk'

    def get_target_school(self, request):
        """Get the target school from the request using the utility function."""
        return get_target_school(request)

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.SUPER_ADMIN:
            return Payment.objects.all()
        if user.role == user.Role.SCHOOL_ADMIN:
            return Payment.objects.filter(school=user.school)
        if user.role == user.Role.STUDENT:
            return Payment.objects.filter(invoice__student__user=user)
        if user.role == user.Role.PARENT:
            return Payment.objects.filter(invoice__student__parent=user)
        return Payment.objects.none()

    def perform_create(self, serializer):
        with transaction.atomic():
            invoice = serializer.validated_data['invoice']
            invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)

            school = self.get_target_school(self.request)
            if invoice.school != school:
                raise PermissionDenied("Invoice not in your school.")

            amount = serializer.validated_data['amount']
            if amount <= 0:
                raise ValidationError({'amount': 'Payment amount must be strictly positive.'})
            if amount > invoice.balance:
                raise ValidationError({'amount': 'Payment amount exceeds invoice balance.'})

            # Lock the school so two payments can't get the same receipt number
            type(school).objects.select_for_update().get(pk=school.pk)
            next_number = Payment.objects.filter(school=school).count() + 1
            receipt_number = f"RCT-{timezone.now().year}-{next_number:05d}"

            # Create the payment first
            payment = serializer.save(
                school=school,
                recorded_by=self.request.user,
                receipt_number=receipt_number,
            )

            # Now recalculate invoice totals including the new payment
            total_paid = invoice.payments.filter(
                status=Payment.Status.COMPLETED
            ).aggregate(total=Sum('amount'))['total'] or Decimal('0')

            invoice.amount_paid = total_paid
            invoice.balance = invoice.adjusted_amount - total_paid
            if invoice.balance <= 0:
                invoice.status = Invoice.Status.PAID
            elif total_paid > 0:
                invoice.status = Invoice.Status.PARTIAL
            else:
                invoice.status = Invoice.Status.UNPAID
            invoice.save(update_fields=['amount_paid', 'balance', 'status'])

            return payment

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        if response.status_code == status.HTTP_201_CREATED:
            payment_id = response.data.get('id')
            if payment_id:
                payment = Payment.objects.get(pk=payment_id)
                invoice = payment.invoice
                invoice.refresh_from_db()
                response.data['invoice'] = InvoiceSerializer(invoice).data
        return response

    @action(detail=True, methods=['post'])
    def void(self, request, pk=None):
        with transaction.atomic():
            payment = get_object_or_404(self.get_queryset().select_for_update(), pk=pk)
            self.check_object_permissions(request, payment)

            if payment.status == Payment.Status.VOIDED:
                raise ValidationError("Payment already voided.")

            void_reason = request.data.get('void_reason', '').strip()
            if not void_reason:
                raise ValidationError({'void_reason': 'Void reason is required and cannot be empty.'})

            invoice = payment.invoice
            invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)

            school = self.get_target_school(request)
            if payment.school != school:
                raise PermissionDenied("Payment not in your school.")

            payment.status = Payment.Status.VOIDED
            payment.voided_by = request.user
            payment.voided_at = timezone.now()
            payment.void_reason = void_reason
            payment.save(update_fields=['status', 'voided_by', 'voided_at', 'void_reason'])

            total_paid = invoice.payments.filter(
                status=Payment.Status.COMPLETED
            ).aggregate(total=Sum('amount'))['total'] or Decimal('0')

            invoice.amount_paid = total_paid
            invoice.balance = invoice.adjusted_amount - total_paid
            if invoice.balance <= 0:
                invoice.status = Invoice.Status.PAID
            elif total_paid > 0:
                invoice.status = Invoice.Status.PARTIAL
            else:
                invoice.status = Invoice.Status.UNPAID
            invoice.save(update_fields=['amount_paid', 'balance', 'status'])

            return Response({'status': 'voided', 'invoice': InvoiceSerializer(invoice).data})

    def update(self, request, *args, **kwargs):
        raise MethodNotAllowed('PUT', detail="Payments cannot be modified. Use void action to reverse.")

    def partial_update(self, request, *args, **kwargs):
        raise MethodNotAllowed('PATCH', detail="Payments cannot be modified. Use void action to reverse.")

    def destroy(self, request, *args, **kwargs):
        raise MethodNotAllowed('DELETE', detail="Payments cannot be deleted. Use void action to reverse.")