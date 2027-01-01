from typing import TypedDict


class RemoteAccountData(TypedDict):
    remote_account_id: str
    email: str


class RemoteCalendarData(TypedDict):
    id: str
    name: str
    url: str
    components: list[str]
