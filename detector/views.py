from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth.models import User
from django.views.decorators.http import require_http_methods

from .forms import ImageUploadForm
from .models import Sighting
from .detection_api import detect_animal, DetectionError
from .iucn_lookup import lookup_species, HIGH_PRIORITY_STATUSES


@login_required(login_url='login')
def home(request):
    """Home page: hiker uploads a photo of wildlife."""
    if request.method == "POST":
        form = ImageUploadForm(request.POST, request.FILES)
        if form.is_valid():
            sighting = form.save(commit=False)
            sighting.user = request.user

            # Step 1: Call the Animal Detect API to get the species_name.
            # See detection_api.py for the real HTTP call + response parsing.
            try:
                detection = detect_animal(sighting.image)
            except DetectionError as exc:
                messages.error(request, str(exc))
                return render(request, "detector/home.html", {"form": form})

            # Step 2: Read the static IUCN Red List CSV file (via pandas)
            # and look up this species_name.
            iucn_info = lookup_species(detection["scientific_name"])

            sighting.scientific_name = detection["scientific_name"]
            sighting.common_name = detection["common_name"]
            sighting.confidence_score = detection["confidence_score"]
            sighting.latitude = detection.get("lat")
            sighting.longitude = detection.get("lon")

            # Step 3: The logic.
            # IF species_name matches a row in the CSV where
            #    status == "Critically Endangered"
            # THEN trigger a high-priority alert.
            # ELSE log the sighting locally as a normal nature-journal entry.
            if iucn_info:
                sighting.conservation_status = iucn_info["conservation_status"]
                sighting.global_population = str(iucn_info["global_population"])

            if iucn_info and iucn_info["conservation_status"] in HIGH_PRIORITY_STATUSES:
                sighting.is_high_priority = True
                sighting.alert_message = (
                    f"\U0001F6A8 You spotted a rare {sighting.common_name}! "
                    f"Logging GPS coordinates for local conservationists."
                )
            else:
                sighting.is_high_priority = False
                if not iucn_info:
                    sighting.conservation_status = "Unknown"
                sighting.alert_message = (
                    f"\u2705 Sighting of {sighting.common_name} logged in your "
                    f"nature journal as a normal entry."
                )

            sighting.save()
            return redirect("result", pk=sighting.pk)
    else:
        form = ImageUploadForm()

    return render(request, "detector/home.html", {"form": form})


@login_required(login_url='login')
def result(request, pk):
    """Result page: show detection + conservation status + alert."""
    sighting = get_object_or_404(Sighting, pk=pk, user=request.user)
    return render(request, "detector/result.html", {"sighting": sighting})


@login_required(login_url='login')
def journal(request):
    """The user's nature journal: every past sighting, normal or rare."""
    sightings = request.user.sightings.all()
    
    # Filtering and sorting
    status_filter = request.GET.get('status', 'all')
    if status_filter != 'all':
        if status_filter == 'rare':
            sightings = sightings.filter(is_high_priority=True)
        else:
            sightings = sightings.filter(conservation_status=status_filter)
    
    return render(request, "detector/journal.html", {
        "sightings": sightings,
        "status_filter": status_filter
    })


@require_http_methods(["GET", "POST"])
def login_view(request):
    """User login page."""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            auth_login(request, user)
            next_url = request.GET.get('next', 'home')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'detector/login.html')


@require_http_methods(["GET", "POST"])
def signup_view(request):
    """User registration page."""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == "POST":
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'detector/signup.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')
            return render(request, 'detector/signup.html')
        
        if password != password_confirm:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'detector/signup.html')
        
        if len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters.')
            return render(request, 'detector/signup.html')
        
        user = User.objects.create_user(username=username, email=email, password=password)
        auth_login(request, user)
        messages.success(request, 'Account created successfully!')
        return redirect('home')
    
    return render(request, 'detector/signup.html')


def logout_view(request):
    """User logout."""
    from django.contrib.auth import logout
    logout(request)
    messages.success(request, 'Logged out successfully.')
    return redirect('login')


@login_required(login_url='login')
def profile(request):
    """User profile page."""
    sighting_count = request.user.sightings.count()
    rare_count = request.user.sightings.filter(is_high_priority=True).count()
    
    return render(request, 'detector/profile.html', {
        'sighting_count': sighting_count,
        'rare_count': rare_count
    })
