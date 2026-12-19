"""Tempo por decisão, com um banco de tempo por mesa."""


class Clock:
    def __init__(self, action_seconds: float = 20, bank_seconds: float = 60):
        self.action_seconds = action_seconds
        self.bank = bank_seconds
        self.bank_limit = bank_seconds
        self._key: object = None
        self._started = 0.0

    def start(self, key: object, now: float) -> None:
        """Inicia a contagem da decisão; repetir a mesma decisão não reinicia."""
        if key != self._key:
            self._key, self._started = key, now

    def remaining(self, now: float) -> float:
        return max(0.0, self.action_seconds + self.bank - (now - self._started))

    def stop(self, now: float) -> None:
        """Desconta do banco o que passou do tempo normal e repõe um pouco."""
        if self._key is None:
            return
        extra = max(0.0, now - self._started - self.action_seconds)
        self.bank = max(0.0, self.bank - extra)
        self.bank = min(self.bank_limit, self.bank + 1)
        self._key = None

    def view(self, now: float) -> dict:
        action = max(0.0, self.action_seconds - (now - self._started))
        return {"action": round(action, 1), "bank": round(self.remaining(now) - action, 1)}
