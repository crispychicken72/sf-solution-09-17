from typing import Dict, List, Set
from collections import defaultdict
import heapq
import time


class UpdateRequest:
    def __init__(self, company: str, user: str, timestamp: int):
        self.company = company
        self.user = user
        self.timestamp = timestamp


class FailedUpdateRequest:
    def __init__(self, update_request: UpdateRequest, failure_messages: List[str]):
        self.updateRequest = update_request
        self.failureMessages = failure_messages


class UpdateServer:
    def __init__(self, storage):
        self.storage = storage
        self.pending_update_requests: Dict['Company', List['UpdateRequest']] = defaultdict(list)
        self.failed_requests: List['FailedUpdateRequest'] = []
        self.suspicious_users: Set['User'] = set()
        self.userToRequestNum: Dict[str, int] = defaultdict(int)

    def execute_all_requests(self):
        """
        Executes all pending requests, starting with the oldest non-expired
        request from the least recently contacted company, and cycling through
        companies in round-robin order.

        This method should repeat the following tasks until there are no more
        companies with pending requests:
        """
        # 1. Find the least recently contacted company
        # 2. Execute the next request for that company
        # 3. Update the company's last connection time to the current time
        lru_company = self.get_least_recently_contacted_company_with_pending_requests()
        self.execute_next_request_for_company(lru_company)
        # self.add_update_request(UpdateRequest(company, user, int(timestamp)))

    def execute_next_request_for_company(self, company: 'Company'):
        """
        Finds and executes the oldest, non-expired pending UpdateRequest for a
        company, adding it to the failed_requests list if it returns any errors,
        and removing it from the pending_update_requests map regardless of whether
        it is successful.

        Note: You may also want to remove expired UpdateRequests from the map in
        this method.
        """
        # TODO: Implement
        pending_update_requests = self.get_pending_requests_for_company[company]
        if not pending_update_requests:
            return

        # we want to keep popping till we reach a timestamp that is valid
        update_request = None
        while pending_update_requests and pending_update_requests[0].timestamp < time.time():
            update_request = self.pending_update_requests[company].pop(0)

        # execute the Update Request here. not sure how you do it
        if update_request.user in self.suspicious_users:
            return

        if self.userToRequestNum.get(update_request.user, 0) > 10:
            self.suspicious_users.add(update_request.user)
            return

        # else process

    def get_pending_requests_for_company(self, company: 'Company') -> List['UpdateRequest']:
        """
        Returns the list of pending requests for a given company.
        """
        return self.pending_update_requests.get(company, [])

    def get_least_recently_contacted_company_with_pending_requests(self) -> 'Company':
        """
        Finds and returns the company in storage that was least recently contacted
        and still has pending requests.
        """
        companies = [
            c for c in self.storage.get_companies()
            if self.get_pending_requests_for_company(c)
        ]
        return min(companies, key=lambda c: c.get_last_connection_time(), default=None)

    def get_suspicious_users(self) -> Set['User']:
        """
        Returns a set of suspicious users.
        """
        return self.suspicious_users

    def add_update_request(self, request: 'UpdateRequest'):
        """
        Adds the given request to the end of the respective Company's list.
        """
        heapq.heappush(self.pending_update_requests[request.get_company()], request)

    def load_update_requests(self, csv_file_name: str):
        """
        Bulk loads UpdateRequests from a .csv file.
        """
        import csv

        try:
            with open(csv_file_name, newline='') as csvfile:
                reader = csv.reader(csvfile)
                for row in reader:
                    company_name, user_id, timestamp = row
                    company = self.storage.get_company_by_name(company_name)
                    user = self.storage.get_user(user_id)
                    self.add_update_request(UpdateRequest(company, user, int(timestamp)))
        except Exception as e:
            print(f"Error importing update requests from {csv_file_name}\n{e}")