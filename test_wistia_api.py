#!/usr/bin/env python3
"""
Test Wistia API connectivity and data availability
"""

import os
from dotenv import load_dotenv
from src.ingestion.wistia_api import WistiaAPIClient

load_dotenv()

def test_api():
    """Test Wistia API connection and data"""

    api_token = os.getenv("WISTIA_API_TOKEN")

    if not api_token:
        print("❌ WISTIA_API_TOKEN not set in .env")
        return

    print("=" * 60)
    print("Testing Wistia API")
    print("=" * 60)
    print(f"\n🔑 API Token: {api_token[:20]}...\n")

    client = WistiaAPIClient(api_token)

    # Test 1: List all media
    print("📊 Test 1: Listing all media projects...")
    try:
        response = client.session.get(
            "https://api.wistia.com/v1/medias.json",
            params={"per_page": 10}
        )
        response.raise_for_status()
        medias = response.json()

        print(f"✅ Found {len(medias)} media items\n")

        for i, media in enumerate(medias[:5], 1):
            print(f"   {i}. ID: {media.get('hashed_id')}")
            print(f"      Name: {media.get('name')}")
            print(f"      Duration: {media.get('duration', 0):.1f}s")
            print(f"      Created: {media.get('created')}")
            print()

    except Exception as e:
        print(f"❌ Error listing media: {e}\n")

    # Test 2: Get stats for specific media
    media_ids = os.getenv("WISTIA_MEDIA_IDS", "v08dlrgr7v,gskhw4w4lm").split(",")

    for media_id in media_ids:
        media_id = media_id.strip()
        print(f"\n📈 Test 2: Getting stats for media {media_id}...")

        try:
            # Try stats endpoint
            stats_url = f"https://api.wistia.com/v1/stats/medias/{media_id}.json"
            response = client.session.get(stats_url)

            if response.status_code == 200:
                stats = response.json()
                print(f"✅ Stats retrieved:")
                print(f"   Load count: {stats.get('load_count', 0)}")
                print(f"   Play count: {stats.get('play_count', 0)}")
                print(f"   Hours watched: {stats.get('hours_watched', 0)}")
                print(f"   Visitor count: {stats.get('visitor_count', 0)}")
            else:
                print(f"⚠️  Stats endpoint returned {response.status_code}")
                print(f"   Response: {response.text[:200]}")

            # Try media details
            print(f"\n📹 Getting media details for {media_id}...")
            details_url = f"https://api.wistia.com/v1/medias/{media_id}.json"
            response = client.session.get(details_url)

            if response.status_code == 200:
                details = response.json()
                print(f"✅ Media details:")
                print(f"   Name: {details.get('name')}")
                print(f"   Duration: {details.get('duration', 0):.1f}s")
                print(f"   Status: {details.get('status')}")
                print(f"   Created: {details.get('created')}")
            else:
                print(f"⚠️  Media details returned {response.status_code}")
                print(f"   Response: {response.text[:200]}")

        except Exception as e:
            print(f"❌ Error: {e}")

    # Test 3: Try visitors endpoint
    print(f"\n\n👥 Test 3: Checking visitors data...")
    for media_id in media_ids[:1]:  # Just test first one
        media_id = media_id.strip()
        try:
            visitors_url = f"https://api.wistia.com/v1/stats/medias/{media_id}/visitors.json"
            response = client.session.get(visitors_url, params={"per_page": 5})

            if response.status_code == 200:
                visitors = response.json()
                print(f"✅ Found {len(visitors)} visitors for {media_id}")

                for i, visitor in enumerate(visitors[:3], 1):
                    print(f"\n   Visitor {i}:")
                    print(f"      IP: {visitor.get('ip_address', 'N/A')}")
                    print(f"      Country: {visitor.get('country', 'N/A')}")
                    print(f"      Load count: {visitor.get('load_count', 0)}")
                    print(f"      Play count: {visitor.get('play_count', 0)}")
            else:
                print(f"⚠️  Visitors endpoint returned {response.status_code}")
                print(f"   Response: {response.text[:200]}")

        except Exception as e:
            print(f"❌ Error: {e}")

    client.close()

    print("\n" + "=" * 60)
    print("✅ API test completed")
    print("=" * 60)

if __name__ == "__main__":
    test_api()
