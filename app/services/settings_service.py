from __future__ import annotations


class SettingsService:
    def load_settings(self) -> dict:
        return {
            "code_length": 4,
            "pages": {
                "privacy-policy": "https://example.com/privacy-policy",
                "terms-of-use": "https://example.com/terms-of-use",
            },
            "app_store_url": "https://apps.apple.com/app/example",
            "google_play_url": "https://play.google.com/store/apps/details?id=example",
        }
