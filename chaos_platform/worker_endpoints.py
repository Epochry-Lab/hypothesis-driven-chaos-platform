from pathlib import Path

import requests


def worker_urls(fallback_url: str) -> list[str]:
    token_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/token")
    ca_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/ca.crt")
    namespace_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/namespace")
    if not token_path.exists() or not ca_path.exists() or not namespace_path.exists():
        return [fallback_url]

    namespace = namespace_path.read_text(encoding="utf-8").strip()
    response = requests.get(
        f"https://kubernetes.default.svc/apis/discovery.k8s.io/v1/namespaces/{namespace}/endpointslices",
        params={"labelSelector": "kubernetes.io/service-name=chaos-worker"},
        headers={"Authorization": f"Bearer {token_path.read_text(encoding='utf-8').strip()}"},
        verify=str(ca_path),
        timeout=2,
    )
    response.raise_for_status()
    addresses = {
        address
        for item in response.json().get("items", [])
        for endpoint in item.get("endpoints", [])
        if endpoint.get("conditions", {}).get("ready", True)
        for address in endpoint.get("addresses", [])
    }
    return [f"http://{address}:8081" for address in sorted(addresses)] or [fallback_url]


def cleanup_fault(fallback_url: str, fault_id: str, timeout: float = 2) -> list[str]:
    failures = []
    for url in worker_urls(fallback_url):
        try:
            requests.delete(f"{url}/faults/{fault_id}", timeout=timeout).raise_for_status()
        except requests.RequestException as error:
            failures.append(f"{url}: {error}")
    return failures
