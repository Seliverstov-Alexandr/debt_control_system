import json
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError


API_URL = "http://127.0.0.1:8000"


def get_dashboard_data():
    url = f"{API_URL}/analytics/dashboard"

    try:
        with urlopen(url, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data

    except (URLError, HTTPError, TimeoutError) as error:
        raise RuntimeError(
            f"Не удалось получить данные от сервера: {error}"
        )
def get_counterparties():
    url = f"{API_URL}/counterparties/"

    try:
        with urlopen(url, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data

    except (URLError, HTTPError, TimeoutError) as error:
        raise RuntimeError(
            f"Не удалось получить список контрагентов: {error}"
        )

def get_counterparties_with_debt():
    url = f"{API_URL}/counterparties/with-debt"

    try:
        with urlopen(url, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data

    except (URLError, HTTPError, TimeoutError) as error:
        raise RuntimeError(
            f"Не удалось получить финансовые данные контрагентов: {error}"
        )

def create_counterparty(
    name: str,
    inn: str,
    kpp: str = "",
    address: str = "",
    contact_person: str = "",
    phone: str = "",
    email: str = ""
):
    url = f"{API_URL}/counterparties/"

    counterparty_data = {
        "name": name,
        "inn": inn,
        "kpp": kpp or None,
        "address": address or None,
        "contact_person": contact_person or None,
        "phone": phone or None,
        "email": email or None
    }

    request = Request(
        url,
        data=json.dumps(counterparty_data, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        error_message = error.read().decode("utf-8")
        raise RuntimeError(
            f"Не удалось создать контрагента: {error_message}"
        )

    except (URLError, TimeoutError) as error:
        raise RuntimeError(
            f"Не удалось связаться с сервером: {error}"
        )


def get_counterparty_details(counterparty_id: int):
    url = f"{API_URL}/counterparties/{counterparty_id}/details"

    try:
        with urlopen(url, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data

    except (URLError, HTTPError, TimeoutError) as error:
        raise RuntimeError(
            f"Не удалось получить информацию о контрагенте: {error}"
        )

def create_payment(invoice_id: int, amount: float, payment_date: str):
    url = f"{API_URL}/payments/"

    payment_data = {
        "invoice_id": invoice_id,
        "amount": amount,
        "payment_date": payment_date
    }

    request = Request(
        url,
        data=json.dumps(payment_data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data

    except HTTPError as error:
        error_message = error.read().decode("utf-8")
        raise RuntimeError(
            f"Не удалось зарегистрировать платеж: {error_message}"
        )

    except (URLError, TimeoutError) as error:
        raise RuntimeError(
            f"Не удалось связаться с сервером: {error}"
        )

def get_aging_report():
    url = f"{API_URL}/analytics/aging"

    try:
        with urlopen(url, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data

    except (URLError, HTTPError, TimeoutError) as error:
        raise RuntimeError(
            f"Не удалось получить отчёт по срокам задолженности: {error}"
        )

def get_manager_report():
    url = f"{API_URL}/analytics/managers"

    try:
        with urlopen(url, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data

    except (URLError, HTTPError, TimeoutError) as error:
        raise RuntimeError(
            f"Не удалось получить отчёт по менеджерам: {error}"
        )

def get_expected_receipts_report():
    url = f"{API_URL}/analytics/expected-receipts"

    try:
        with urlopen(url, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data

    except (URLError, HTTPError, TimeoutError) as error:
        raise RuntimeError(
            f"Не удалось получить отчёт ожидаемых поступлений: {error}"
        )

def get_counterparty_scoring(counterparty_id: int):
    url = f"{API_URL}/counterparties/{counterparty_id}/scoring"

    try:
        with urlopen(url, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data

    except HTTPError as error:
        error_message = error.read().decode("utf-8")
        raise RuntimeError(
            f"Не удалось получить оценку риска контрагента: {error_message}"
        )

    except (URLError, TimeoutError) as error:
        raise RuntimeError(
            f"Не удалось связаться с сервером: {error}"
        )

def create_contract(
    counterparty_id: int,
    number: str,
    contract_date: str,
    amount: float,
    manager_name: str = ""
):
    url = f"{API_URL}/contracts/"

    contract_data = {
        "counterparty_id": counterparty_id,
        "number": number,
        "date": contract_date,
        "amount": amount,
        "manager_name": manager_name or None
    }

    request = Request(
        url,
        data=json.dumps(contract_data, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        error_message = error.read().decode("utf-8")
        raise RuntimeError(
            f"Не удалось создать договор: {error_message}"
        )

    except (URLError, TimeoutError) as error:
        raise RuntimeError(
            f"Не удалось связаться с сервером: {error}"
        )

def create_invoice(
    contract_id: int,
    number: str,
    amount: float,
    issue_date: str,
    due_date: str
):
    url = f"{API_URL}/invoices/"

    invoice_data = {
        "contract_id": contract_id,
        "number": number,
        "amount": amount,
        "issue_date": issue_date,
        "due_date": due_date
    }

    request = Request(
        url,
        data=json.dumps(invoice_data, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        error_message = error.read().decode("utf-8")
        raise RuntimeError(
            f"Не удалось создать счёт: {error_message}"
        )

    except (URLError, TimeoutError) as error:
        raise RuntimeError(
            f"Не удалось связаться с сервером: {error}"
        )

def update_counterparty(
    counterparty_id: int,
    contact_person: str,
    phone: str,
    email: str
):
    url = f"{API_URL}/counterparties/{counterparty_id}/"

    counterparty_data = {
        "contact_person": contact_person or None,
        "phone": phone or None,
        "email": email or None
    }

    request = Request(
        url,
        data=json.dumps(
            counterparty_data,
            ensure_ascii=False
        ).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="PATCH"
    )

    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        error_message = error.read().decode("utf-8")
        raise RuntimeError(
            f"Не удалось обновить данные контрагента: {error_message}"
        )

    except (URLError, TimeoutError) as error:
        raise RuntimeError(
            f"Не удалось связаться с сервером: {error}"
        )