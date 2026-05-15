"""
Setup Guide for Social Media API Keys
Get FREE API access for Instagram, Reddit, Twitter
"""

def print_setup_guide():
    """Print comprehensive setup guide"""
    
    print("\n" + "="*70)
    print("🔑 SOCIAL MEDIA API SETUP GUIDE")
    print("="*70)
    
    print("\n📱 1. REDDIT API (FREE - 5 minutes)")
    print("-"*70)
    print("Step 1: Go to https://www.reddit.com/prefs/apps")
    print("Step 2: Scroll down and click 'Create App' or 'Create Another App'")
    print("Step 3: Fill in:")
    print("   - Name: DemandIQ Bot")
    print("   - App type: Select 'script'")
    print("   - Description: Demand forecasting research")
    print("   - About URL: Leave blank")
    print("   - Redirect URI: http://localhost:8000")
    print("Step 4: Click 'Create app'")
    print("Step 5: Copy your credentials:")
    print("   - CLIENT_ID: (under 'personal use script')")
    print("   - CLIENT_SECRET: (labeled 'secret')")
    print("\n📝 Add to backend/.env:")
    print("   REDDIT_CLIENT_ID=your_client_id_here")
    print("   REDDIT_CLIENT_SECRET=your_client_secret_here")
    
    print("\n\n📷 2. INSTAGRAM API (Optional - Rate Limited)")
    print("-"*70)
    print("⚠️  Note: Instagram requires login credentials")
    print("⚠️  Rate limits are strict - use sparingly")
    print("\nOption A - Personal Account (Simple):")
    print("   Just add your Instagram username/password to .env")
    print("   INSTAGRAM_USERNAME=your_username")
    print("   INSTAGRAM_PASSWORD=your_password")
    print("\nOption B - Meta Developer API (Complex but Better):")
    print("Step 1: Go to https://developers.facebook.com/")
    print("Step 2: Create App → Business → Display Name: DemandIQ")
    print("Step 3: Add Instagram Basic Display")
    print("Step 4: Configure OAuth redirect URI")
    print("Step 5: Get Access Token")
    print("   (Follow: https://developers.facebook.com/docs/instagram-basic-display-api/getting-started)")
    
    print("\n\n🐦 3. TWITTER API v2 (FREE TIER)")
    print("-"*70)
    print("Step 1: Go to https://developer.twitter.com/en/portal/dashboard")
    print("Step 2: Sign up for Twitter Developer account")
    print("Step 3: Create a new Project and App")
    print("   - Project Name: DemandIQ Forecasting")
    print("   - App Name: DemandIQ Bot")
    print("   - Use case: Student / Learning")
    print("Step 4: Go to your App → Keys and Tokens")
    print("Step 5: Generate Bearer Token")
    print("\n📝 Add to backend/.env:")
    print("   TWITTER_BEARER_TOKEN=your_bearer_token_here")
    print("\n💡 Free Tier Limits:")
    print("   - 500,000 tweets per month")
    print("   - Sufficient for our use case")
    
    print("\n\n" + "="*70)
    print("✅ QUICK START CHECKLIST")
    print("="*70)
    print("□ Create Reddit App (5 min) - REQUIRED")
    print("□ Add Reddit credentials to .env")
    print("□ (Optional) Setup Twitter API (10 min)")
    print("□ (Optional) Add Instagram credentials")
    print("□ Test with: python test_social_apis.py")
    
    print("\n\n" + "="*70)
    print("🎯 RECOMMENDED SETUP (Minimum)")
    print("="*70)
    print("For best results with FREE APIs:")
    print("1. ✅ Reddit (MUST HAVE - Easy setup, great data)")
    print("2. ✅ Twitter (Recommended - Real-time trends)")
    print("3. ⚠️  Instagram (Optional - High rate limits)")
    
    print("\n\n💡 PRO TIP:")
    print("Even with just Reddit API, you'll get EXCELLENT social data!")
    print("Reddit communities are very active in tech/gadgets discussions.")
    
    print("\n" + "="*70 + "\n")

def create_env_template():
    """Create .env template with all required keys"""
    
    template = """# DemandIQ Social Media API Configuration
# Follow setup_social_apis.py guide to get these keys

# ==================== REDDIT API (REQUIRED) ====================
# Get from: https://www.reddit.com/prefs/apps
REDDIT_CLIENT_ID=your_reddit_client_id_here
REDDIT_CLIENT_SECRET=your_reddit_client_secret_here

# ==================== TWITTER API (RECOMMENDED) ====================
# Get from: https://developer.twitter.com/en/portal/dashboard
TWITTER_BEARER_TOKEN=your_twitter_bearer_token_here

# ==================== INSTAGRAM (OPTIONAL) ====================
# Option 1: Personal Login (Simple but rate-limited)
INSTAGRAM_USERNAME=your_instagram_username
INSTAGRAM_PASSWORD=your_instagram_password

# Option 2: Meta Developer API (Better)
# INSTAGRAM_ACCESS_TOKEN=your_access_token_here

# ==================== FLASK CONFIGURATION ====================

SECRET_KEY=demandiq_secret_12345
JWT_SECRET_KEY=demandiq_jwt_secret_67890
FLASK_ENV=development

# ==================== DATABASE ====================
DATABASE_URL=sqlite:///demandiq.db
"""
    
    with open('backend/.env.template', 'w') as f:
        f.write(template)
    
    print("✅ Created .env.template file")
    print("   Copy to .env and fill in your API keys!")

if __name__ == '__main__':
    print_setup_guide()
    create_env_template()