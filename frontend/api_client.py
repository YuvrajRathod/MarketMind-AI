import os

import httpx


API_BASE_URL = os.getenv(
    "MARKETMIND_API_URL",
    "http://127.0.0.1:8000",
).rstrip("/")


class APIError(Exception):
    pass


def api_request(
    method: str,
    endpoint: str,
    params: dict | None = None,
    payload: dict | None = None,
    timeout: float = 120,
):

    try:

        response = httpx.request(
            method=method,
            url=f"{API_BASE_URL}{endpoint}",
            params=params,
            json=payload,
            timeout=timeout,
        )

        response.raise_for_status()

        return response.json()

    except httpx.ConnectError:

        raise APIError(
            "Backend unavailable. Start the FastAPI server."
        ) from None

    except httpx.TimeoutException:

        raise APIError(
            "Request timed out. The backend operation may still be running."
        ) from None

    except httpx.HTTPStatusError as exc:

        try:

            detail = exc.response.json().get(
                "detail",
                "Request failed",
            )

        except ValueError:

            detail = "Request failed"

        raise APIError(
            f"HTTP {exc.response.status_code}: {detail}"
        ) from None

    except httpx.RequestError:

        raise APIError(
            "Unable to communicate with the backend."
        ) from None

    except ValueError:

        raise APIError(
            "Backend returned an invalid response."
        ) from None


def get(endpoint, params=None, timeout=120):

    return api_request(
        "GET",
        endpoint,
        params=params,
        timeout=timeout,
    )


def post(endpoint, payload=None, timeout=120):

    return api_request(
        "POST",
        endpoint,
        payload=payload,
        timeout=timeout,
    )


def put(endpoint, payload=None, timeout=120):

    return api_request(
        "PUT",
        endpoint,
        payload=payload,
        timeout=timeout,
    )


def delete(endpoint, params=None, timeout=120):

    return api_request(
        "DELETE",
        endpoint,
        params=params,
        timeout=timeout,
    )
