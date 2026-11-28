from decimal import Decimal


def letter_grade_for_score(score):
    score = Decimal(str(score))
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"
