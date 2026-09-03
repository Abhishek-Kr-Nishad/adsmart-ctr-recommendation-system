from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from products.models import Product
from reviews.models import Review
from accounts.models import UserProfile
from recommendation.models import RecommendationHistory
from .models import ProcessingLog

# Celery task imports
from reviews.tasks import run_etl_pipeline_task
from ctr_prediction.tasks import retrain_ctr_model_task

# 1. User Profile Inline for User Admin
class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = "User Profile Preferences"

class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)

# Re-register UserAdmin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)

# 2. Product Admin
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("asin", "title", "brand", "price", "average_rating", "review_count")
    search_fields = ("asin", "title", "brand", "description")
    list_filter = ("brand", "average_rating")
    ordering = ("-review_count",)

# 3. Review Admin
@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "reviewer_id", "rating", "verified_purchase", "sentiment", "sentiment_score")
    search_fields = ("reviewer_id", "product__asin", "review_text")
    list_filter = ("rating", "verified_purchase", "sentiment")
    ordering = ("-id",)

# 4. Recommendation History Admin
@admin.register(RecommendationHistory)
class RecommendationHistoryAdmin(admin.ModelAdmin):
    list_display = ("user", "product", "ctr_score", "similarity_score", "popularity_score", "final_score", "clicked", "timestamp")
    search_fields = ("user__username", "product__asin")
    list_filter = ("clicked", "timestamp")
    ordering = ("-timestamp",)

# 5. Processing Log / Ingestion Admin
@admin.register(ProcessingLog)
class ProcessingLogAdmin(admin.ModelAdmin):
    list_display = ("job_id", "status", "processed_chunks", "total_records", "created_at")
    list_filter = ("status", "created_at")
    readonly_fields = ("job_id", "created_at")
    
    actions = ["trigger_mock_etl_job", "trigger_ctr_retraining"]
    
    @admin.action(description="Trigger ETL using Mock Dataset")
    def trigger_mock_etl_job(self, request, queryset):
        # Create log entry
        log_entry = ProcessingLog.objects.create(status="IN_PROGRESS")
        
        # Trigger Celery task asynchronously
        # We point it to the generated mock data files
        reviews_file = "data/Cell_Phones_and_Accessories_mock.jsonl"
        meta_file = "data/meta_Cell_Phones_and_Accessories_mock.jsonl"
        
        run_etl_pipeline_task.delay(
            reviews_file_path=reviews_file,
            meta_file_path=meta_file,
            job_id_str=str(log_entry.job_id)
        )
        self.message_user(request, f"ETL Background Job {log_entry.job_id} triggered successfully.")

    @admin.action(description="Trigger ML CTR Model Retraining")
    def trigger_ctr_retraining(self, request, queryset):
        # Trigger model retraining celery task
        retrain_ctr_model_task.delay()
        self.message_user(request, "Celery CTR Retraining task dispatched successfully.")
