"""Un client Python de l'API, utilisé par l'interface et par le simulateur."""

import httpx


class APIError(Exception):
    def __init__(self, code: int, detail: str):
        super().__init__(f"{code} : {detail}")
        self.code, self.detail = code, detail


class RetardClient:
    def __init__(self, url="http://localhost:8000", api_key: str | None = None, http=None):
        self.http = http or httpx.Client(base_url=url, timeout=180)
        self.headers = {"X-API-Key": api_key} if api_key else {}

    def _post(self, route: str, corps: dict) -> dict:
        r = self.http.post(route, json=corps, headers=self.headers)
        if r.status_code != 200:
            try:
                detail = r.json().get("detail", "")
            except ValueError:
                detail = r.text[:200]
            raise APIError(r.status_code, str(detail))
        return r.json()

    def predict(self, livraison: dict) -> dict:
        return self._post("/v1/predict", livraison)

    def explain(self, livraison: dict) -> dict:
        return self._post("/v1/explain", livraison)

    def question(self, question: str) -> dict:
        return self._post("/v1/question", {"question": question})
