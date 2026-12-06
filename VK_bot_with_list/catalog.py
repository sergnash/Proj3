from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Service:
    id: str
    emoji: str
    name: str
    price: int
    description: str

    @property
    def title(self) -> str:
        return f"{self.emoji} {self.name}"

    @property
    def button_text(self) -> str:
        return self.title

    @property
    def price_text(self) -> str:
        return f"{self.price} ₽"


SERVICES: dict[str, Service] = {
    "wash": Service(
        id="wash",
        emoji="🚗",
        name="Комплексная мойка",
        price=1500,
        description=(
            "Мойка автомобиля снаружи (кузов, колёса, диски, арки, стёкла, зеркала), "
            "пылесос салона, влажная уборка пластика, чистка ковриков"
        ),
    ),
    "dry_cleaning": Service(
        id="dry_cleaning",
        emoji="🧽",
        name="Химчистка салона",
        price=7000,
        description=(
            "Глубокая очистка сидений, ковролина, потолка, специальная обработка "
            "дверных карт и пластиковых элементов"
        ),
    ),
    "polish": Service(
        id="polish",
        emoji="✨",
        name="Полировка кузова",
        price=12000,
        description="Удаление мелких царапин, восстановление блеска лакокрасочного покрытия",
    ),
    "ceramic": Service(
        id="ceramic",
        emoji="🛡",
        name="Керамическое покрытие",
        price=25000,
        description=(
            "Нанесение защитного керамического слоя, который сохраняет блеск "
            "автомобиля до нескольких лет"
        ),
    ),
    "anti_rain": Service(
        id="anti_rain",
        emoji="☔",
        name="Антидождь",
        price=3000,
        description="Защитное покрытие стекол для улучшения видимости во время дождя",
    ),
}
