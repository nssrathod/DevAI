import os
from math import sqrt


class Calculator:
    def add(self, a, b):
        return self.helper(a) + b

    def helper(self, x):
        return abs(x)


def compute_distance(x1, y1, x2, y2):
    calc = Calculator()
    return sqrt(calc.add(x1, x2) ** 2 + calc.add(y1, y2) ** 2)