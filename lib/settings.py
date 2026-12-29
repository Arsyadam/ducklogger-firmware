from json import load as json_load

class Settings:
    def __init__(self, path="settings.json") -> None:
        self.load_from_file(path=path)

    def load_from_file(self, path):
        with open(path, "r") as f:
            settings_data = json_load(f)

        self.mode = settings_data["mode"]
        self.ssid = settings_data["ssid"]
        self.password = settings_data["password"]
        self.device_id = settings_data.get("device_id", "")
        self.device_secret = settings_data.get("device_secret", "")
        self.api_base = (settings_data.get("api_base", "") or "").rstrip("/")
        self.poll_ms = int(settings_data.get("poll_ms", 3000) or 3000)

    def cloud_enabled(self):
        return bool(self.api_base and self.device_id and self.device_secret)
