"""Le contrat de l'API : un schéma sert à valider, documenter et typer."""

from pydantic import BaseModel, ConfigDict, Field


class Livraison(BaseModel):
    """Ce que l'on sait d'un colis au moment de sa remise au transporteur."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "distance_km": 2300,
                "meme_etat": False,
                "poids_kg": 1.5,
                "volume_l": 12,
                "prix": 120,
                "frais_port": 35,
                "nb_articles": 1,
                "delai_preparation_j": 6,
                "jours_restants": 7,
                "transport_recent_j": 6,
            }
        },
    )

    distance_km: float = Field(ge=0, le=6000, description="Distance vendeur-client (km)")
    meme_etat: bool = Field(description="Vendeur et client dans le même État")
    poids_kg: float = Field(ge=0, le=200, description="Poids total (kg)")
    volume_l: float = Field(ge=0, le=2000, description="Volume total (litres)")
    prix: float = Field(ge=0, le=20000, description="Prix des articles")
    frais_port: float = Field(ge=0, le=3000, description="Frais de port")
    nb_articles: int = Field(ge=1, le=50, description="Nombre d'articles")
    delai_preparation_j: float = Field(ge=0, le=60, description="Jours entre achat et remise")
    jours_restants: float = Field(
        ge=0, le=90, description="Jours avant la date promise (0 : à livrer aujourd'hui)"
    )
    transport_recent_j: float | None = Field(
        default=None,
        ge=1,
        le=60,
        description="Durée moyenne du transport sur les 30 derniers jours (vide : dernière connue)",
    )


class PredictionOut(BaseModel):
    probabilite_retard: float
    alerte: bool
    seuil: float


class ExplicationOut(BaseModel):
    base: float
    contributions: dict[str, float]
    logit: float
    probabilite_retard: float


class QuestionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=500)


class ReponseOut(BaseModel):
    reponse: str
    sources: list[str]
