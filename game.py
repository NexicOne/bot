import random as r


def spin():
    return r.randint(0, 36)


def color_of(num):
    if num == 0:
        return "zero"
    if num <= 18:
        return "red"
    return "black"


def max_bet(bank):
    if bank <= 0:
        return 0
    return max(1, bank // 10)


def parse_bet(text, bank):
    limit = max_bet(bank)
    if limit == 0:
        return None, "Банк пуст, ставить нечем"
    if text is None:
        return None, "Ставка должна быть числом"
    try:
        bet = int(text.strip())
    except ValueError:
        return None, "Ставка должна быть целым числом"
    if bet <= 0:
        return None, "Ставка должна быть больше нуля"
    if bet > limit:
        return None, f"Максимальная ставка сейчас: {limit}"
    return bet, None


def play(color, bet):
    """Один раунд. Возвращает (что выпало, выиграл ли игрок)."""
    if color not in ("red", "black"):
        raise ValueError("Ставить можно только на red или black")
    rolled = spin()
    win = color_of(rolled) == color
    return rolled, win