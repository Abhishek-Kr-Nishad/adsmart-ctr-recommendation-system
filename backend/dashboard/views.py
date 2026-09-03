# Dashboard app views
from django.http import HttpResponse

def index(request):
    return HttpResponse("AdSmart Admin Dashboard API extensions.")
