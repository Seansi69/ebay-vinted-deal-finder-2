import os, time, base64, requests

class EbayAPIError(RuntimeError): pass

class EbayClient:
    TOKEN_URLS = {
        "production": "https://api.ebay.com/identity/v1/oauth2/token",
        "sandbox": "https://api.sandbox.ebay.com/identity/v1/oauth2/token",
    }
    API_URLS = {
        "production": "https://api.ebay.com/buy/browse/v1",
        "sandbox": "https://api.sandbox.ebay.com/buy/browse/v1",
    }

    def __init__(self, client_id, client_secret, env="production"):
        if env not in self.API_URLS: raise ValueError("EBAY_ENV must be production or sandbox")
        self.client_id, self.client_secret, self.env = client_id, client_secret, env
        self.token, self.expires_at = None, 0

    @classmethod
    def from_env(cls):
        cid, secret = os.getenv("EBAY_CLIENT_ID"), os.getenv("EBAY_CLIENT_SECRET")
        if not cid or not secret: raise EbayAPIError("Set EBAY_CLIENT_ID and EBAY_CLIENT_SECRET in .env")
        return cls(cid, secret, os.getenv("EBAY_ENV", "production"))

    def _get_token(self):
        if self.token and time.time() < self.expires_at - 60: return self.token
        basic = base64.b64encode(f"{self.client_id}:{self.client_secret}".encode()).decode()
        response = requests.post(self.TOKEN_URLS[self.env],
            headers={"Authorization": f"Basic {basic}", "Content-Type": "application/x-www-form-urlencoded"},
            data={"grant_type": "client_credentials", "scope": "https://api.ebay.com/oauth/api_scope"}, timeout=30)
        if not response.ok: raise EbayAPIError(f"eBay OAuth error {response.status_code}: {response.text[:500]}")
        data = response.json()
        self.token = data["access_token"]
        self.expires_at = time.time() + int(data.get("expires_in", 7200))
        return self.token

    def search(self, query, limit=50, offset=0, uk_only=True, buy_now=True):
        params = {"q": query, "limit": min(max(int(limit), 1), 200), "offset": max(int(offset), 0),
                  "filter": "buyingOptions:{FIXED_PRICE}" if buy_now else ""}
        if uk_only:
            params["filter"] = (params["filter"] + ",") if params["filter"] else ""
            params["filter"] += "itemLocationCountry:GB"
        headers = {"Authorization": f"Bearer {self._get_token()}",
                   "X-EBAY-C-MARKETPLACE-ID": "EBAY_GB"}
        url = self.API_URLS[self.env] + "/item_summary/search"
        response = requests.get(url, headers=headers, params=params, timeout=30)
        if response.status_code == 429: raise EbayAPIError("eBay rate limit reached (HTTP 429); wait before scanning again.")
        if not response.ok: raise EbayAPIError(f"Browse API error {response.status_code}: {response.text[:500]}")
        return response.json().get("itemSummaries", [])
