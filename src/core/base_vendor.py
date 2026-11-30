
from abc import ABC, abstractmethod


class BaseVendorProcessor(ABC):

    def __init__(self, vendor_name):

        self.vendor_name = vendor_name

    @abstractmethod
    def load_vendor_data(self, files):

        pass

    @abstractmethod
    def process(self, files):

        pass


class OtherVendorProcessor(BaseVendorProcessor):

    def load_vendor_data(self, files):
        pass

    def process(self, files):
        pass