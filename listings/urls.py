from django.urls import path

from . import views

app_name = "listings"

urlpatterns = [
    path("", views.home, name="home"),
    path("properties/", views.property_list, name="property_list"),
    path("properties/<slug:slug>/", views.property_detail, name="property_detail"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("inquiry/", views.submit_inquiry, name="submit_inquiry"),
]
