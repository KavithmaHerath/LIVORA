from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Avg
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.reviews.models import Review
from apps.reviews.forms import ReviewAdminForm
from .decorators import admin_required
from .models import ActivityLog


@admin_required
def review_list(request):
    reviews = Review.objects.select_related(
        "customer", "product"
    ).order_by("-created_at")

    selected_status = request.GET.get("status", "")
    search = request.GET.get("search", "").strip()

    if selected_status in Review.Status.values:
        reviews = reviews.filter(status=selected_status)

    if search:
        reviews = reviews.filter(
            product__name__icontains=search
        ) | reviews.filter(
            customer__email__icontains=search
        ) | reviews.filter(
            title__icontains=search
        )

    summary = {
        "total": Review.objects.count(),
        "pending": Review.objects.filter(
            status=Review.Status.PENDING
        ).count(),
        "approved": Review.objects.filter(
            status=Review.Status.APPROVED
        ).count(),
        "rejected": Review.objects.filter(
            status=Review.Status.REJECTED
        ).count(),
        "average": Review.objects.filter(
            status=Review.Status.APPROVED
        ).aggregate(value=Avg("rating"))["value"] or 0,
    }

    page_obj = Paginator(reviews, 10).get_page(
        request.GET.get("page")
    )

    return render(request, "dashboard/reviews/review_list.html", {
        "page_obj": page_obj,
        "reviews": page_obj.object_list,
        "summary": summary,
        "selected_status": selected_status,
        "search": search,
        "status_choices": Review.Status.choices,
    })


@admin_required
def review_edit(request, review_id):
    review = get_object_or_404(Review, pk=review_id)

    if request.method == "POST":
        form = ReviewAdminForm(request.POST, instance=review)

        if form.is_valid():
            form.save()

            ActivityLog.objects.create(
                actor=request.user,
                action="Review updated",
                details=f"Updated review #{review.pk} for {review.product.name}.",
            )

            messages.success(request, "Review updated successfully.")
            return redirect("dashboard:review_list")
    else:
        form = ReviewAdminForm(instance=review)

    return render(request, "dashboard/reviews/review_edit.html", {
        "form": form,
        "review": review,
    })


@admin_required
@require_POST
def review_set_status(request, review_id, status):
    review = get_object_or_404(Review, pk=review_id)

    if status not in [Review.Status.APPROVED, Review.Status.REJECTED]:
        messages.error(request, "Invalid review status.")
        return redirect("dashboard:review_list")

    review.status = status
    review.save(update_fields=["status", "updated_at"])

    ActivityLog.objects.create(
        actor=request.user,
        action=f"Review {status.lower()}",
        details=f"Review #{review.pk} for {review.product.name}.",
    )

    messages.success(
        request,
        f"Review {status.lower()} successfully.",
    )
    return redirect("dashboard:review_list")


@admin_required
@require_POST
def review_delete(request, review_id):
    review = get_object_or_404(Review, pk=review_id)
    details = f"Deleted review #{review.pk} for {review.product.name}."

    review.delete()

    ActivityLog.objects.create(
        actor=request.user,
        action="Review deleted",
        details=details,
    )

    messages.success(request, "Review deleted successfully.")
    return redirect("dashboard:review_list")