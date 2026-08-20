PARTNER_CODE_CHOICES = (
    ("internal", "Internal"),
    ("apple_app_store", "Apple App Store"),
    ("digible", "Digible"),
    ("google_play_store", "Google Play Store"),
    ("minu", "Minu"),
    ("playhub", "PlayHub"),
    ("roku", "Roku"),
    ("samsung_galaxy_store", "Samsung Galaxy Store"),
    ("samsung_tv", "Samsung TV"),
    ("stripe", "Stripe"),
    ("vindi", "Vindi"),
    ("vizio", "Vizio"),
    ("wister", "Wister"),
)

PARTNER_CODE_LABELS = dict(PARTNER_CODE_CHOICES)

# NOTE: HMAC only, since the JWT config signs and verifies with a single shared secret
JWT_ALGORITHM_CHOICES = (
    ("", "Use the environment value"),
    ("HS256", "HS256"),
    ("HS384", "HS384"),
    ("HS512", "HS512"),
)
