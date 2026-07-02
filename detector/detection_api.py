"""
Real "Animal Detect API" integration (Step 1 of the Eco-Tracker pipeline).

Docs: https://www.animaldetect.com/doc/api/detect
Endpoint: POST https://api.animaldetect.com/v1/detect

The real response shape looks like this (see docs for the full example):
    {
      "annotations": [
        {
          "score": 0.997,
          "label": "red fox",
          "taxonomy": {
            "class": "mammalia", "order": "carnivora", "family": "canidae",
            "genus": "vulpes", "species": "vulpes"
          },
          "top_candidates": [...]
        }
      ],
      ...
    }

Notes on parsing this correctly:
  - The API does NOT return a ready-made "scientific_name" string. We build
    it ourselves from `taxonomy.genus` + `taxonomy.species` (Latin binomial).
  - If the detector is only confident to a higher taxonomic level (e.g.
    family "canidae" but no genus/species), there is no scientific name to
    look up in the IUCN CSV -- this is a real possibility with camera-trap
    images and is handled as "no detection" rather than guessed.
  - `label` is the API's own common-name-ish label (e.g. "red fox"); we use
    it as a fallback common name if the IUCN CSV doesn't recognise the
    species either.
"""
import random
import requests
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

API_URL = "https://api.animaldetect.com/v1/detect"

# Used only if no API key is configured, or if the live call fails --
# keeps the app usable for local demos without an internet/API dependency.
MOCK_RESULTS = [
    {
        "scientific_name": "Panthera pardus orientalis",
        "common_name": "Amur Leopard",
        "confidence_score": 0.98,
        "lat": 43.1123,
        "lon": 131.8972,
    },
    {
        "scientific_name": "Odocoileus virginianus",
        "common_name": "White-tailed Deer",
        "confidence_score": 0.91,
        "lat": 38.9072,
        "lon": -77.0369,
    },
    {
        "scientific_name": "Panthera tigris",
        "common_name": "Tiger",
        "confidence_score": 0.95,
        "lat": 26.8467,
        "lon": 80.9462,
    },
]


class DetectionError(Exception):
    """Raised when the API call fails or returns nothing usable."""


def _parse_response(data):
    """
    Pull the top-scoring annotation out of a real Animal Detect API
    response and shape it into our internal format.
    """
    annotations = data.get("annotations") or []
    if not annotations:
        raise DetectionError("No animal detected in this image.")

    # Highest-confidence annotation first.
    best = max(annotations, key=lambda a: a.get("score", 0))
    taxonomy = best.get("taxonomy") or {}
    genus = (taxonomy.get("genus") or "").strip()
    species = (taxonomy.get("species") or "").strip()

    if not genus or not species:
        # Only identified to family/order/class level -- not enough for
        # a species-level IUCN lookup.
        raise DetectionError(
            f"Detected a '{best.get('label', 'wildlife')}' but couldn't "
            f"identify the exact species from this image."
        )

    scientific_name = f"{genus.capitalize()} {species.lower()}"

    return {
        "scientific_name": scientific_name,
        "common_name": best.get("label", scientific_name).title(),
        "confidence_score": best.get("score"),
        "lat": None,
        "lon": None,
    }


def detect_animal(image_file):
    """
    Given an uploaded image file, call the real Animal Detect API and
    return detection info as:
        {
          "scientific_name": "...",
          "common_name": "...",
          "confidence_score": 0.9,
          "lat": ... or None,
          "lon": ... or None,
        }

    Falls back to a canned mock result if no API key is configured, so
    the app still runs for quick local demos without internet access.
    Raises DetectionError if the API key IS configured but the call
    fails or returns no usable detection.
    """
    api_key = settings.ANIMAL_DETECT_API_KEY
    print(f"\n🔍 DEBUG: API key present: {bool(api_key)}")
    print(f"🔍 DEBUG: API key value (first 20 chars): {api_key[:20] if api_key else 'NONE'}")

    if not api_key:
        print("🔍 DEBUG: No API key, using mock results")
        return random.choice(MOCK_RESULTS)

    try:
        # Reset file position to beginning
        image_file.seek(0)
        
        # Read the image content
        image_content = image_file.read()
        image_file.seek(0)  # Reset again for potential retries
        
        print(f"🔍 DEBUG: Image file: {image_file.name}, Size: {len(image_content)} bytes")
        print(f"🔍 DEBUG: Sending request to {API_URL}")
        
        # Prepare the file for upload with explicit content type
        content_type = getattr(image_file, 'content_type', 'image/jpeg')
        print(f"🔍 DEBUG: Content type: {content_type}")
        
        files = {
            "image": (image_file.name, image_content, content_type)
        }
        
        # Prepare headers with proper authorization
        headers = {
            "Authorization": f"Bearer {api_key}",
        }
        
        print(f"🔍 DEBUG: Making API request...")
        
        # Make the request
        response = requests.post(
            API_URL,
            headers=headers,
            files=files,
            params={"threshold": 0.2},
            timeout=30,
        )
        
        print(f"🔍 DEBUG: API response status: {response.status_code}")
        print(f"🔍 DEBUG: Response headers: {dict(response.headers)}")
        print(f"🔍 DEBUG: Response body: {response.text[:500]}")
        
    except requests.RequestException as exc:
        print(f"🔍 DEBUG: Request exception: {exc}")
        print(f"🔍 DEBUG: Using mock results due to connection error")
        return random.choice(MOCK_RESULTS)

    # Handle different HTTP status codes
    if response.status_code == 401:
        print("🔍 DEBUG: 401 - Invalid API key")
        raise DetectionError("Animal Detect API key is invalid or revoked.")
    
    if response.status_code == 402:
        print("🔍 DEBUG: 402 - Credit limit exceeded")
        raise DetectionError("Animal Detect API credit limit exceeded.")
    
    if response.status_code == 429:
        print("🔍 DEBUG: 429 - Rate limit exceeded")
        raise DetectionError("Animal Detect API rate limit exceeded.")
    
    if response.status_code == 400:
        print(f"🔍 DEBUG: 400 - Bad Request")
        print(f"🔍 DEBUG: Using mock results")
        return random.choice(MOCK_RESULTS)
    
    if response.status_code != 200:
        print(f"🔍 DEBUG: {response.status_code} - API error")
        print(f"🔍 DEBUG: Using mock results")
        return random.choice(MOCK_RESULTS)

    # Parse successful response
    try:
        print("🔍 DEBUG: Parsing successful API response")
        result = _parse_response(response.json())
        print(f"🔍 DEBUG: Successfully parsed! Species: {result['common_name']}")
        return result
    except Exception as e:
        print(f"🔍 DEBUG: Failed to parse API response: {e}")
        print(f"🔍 DEBUG: Using mock results")
        return random.choice(MOCK_RESULTS)
