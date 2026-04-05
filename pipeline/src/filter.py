from typing import Generic, TypeVar

IN = TypeVar('IN')
OUT = TypeVar('OUT')

class Filter(Generic[IN, OUT]):
    def __init__(self):
        pass

    def process(self, data: IN) -> OUT:
        pass

    def __call__(self, data: IN) -> OUT:
        return self.process(data)
    
    def __str__(self) -> str:
        return f"{self.__class__.__name__}"