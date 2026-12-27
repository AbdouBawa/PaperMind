"""Formate für Kisten und Ablageort."""

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class BoxOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    number: int
    active: bool
    # Zuletzt vergebenes Blatt, 0 = noch leer
    last_sheet: int


class BoxUpdate(BaseModel):
    active: bool


class PlaceOut(BaseModel):
    """``text`` leer: kein Ablageort. ``box`` und Blätter sind fürs Formular, nur gesetzt, wenn es ein Bereich ist."""

    text: str | None
    box: int | None
    first_sheet: int | None
    last_sheet: int | None


class PlaceIn(BaseModel):
    """``box: null`` entfernt den Ablageort. Ohne ``last_sheet`` ist es ein einzelnes Blatt."""

    box: int | None
    first_sheet: int | None = Field(default=None, ge=1, le=100_000)
    last_sheet: int | None = Field(default=None, ge=1, le=100_000)

    @model_validator(mode="after")
    def _complete(self) -> Self:
        if self.box is not None and self.first_sheet is None:
            raise ValueError("Bitte ein Blatt angeben.")
        if self.first_sheet and self.last_sheet and self.last_sheet < self.first_sheet:
            raise ValueError("Das letzte Blatt liegt vor dem ersten.")
        return self
