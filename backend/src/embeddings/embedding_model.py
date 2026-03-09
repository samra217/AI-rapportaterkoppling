from dataclasses import dataclass
from typing import List

@dataclass
class Embedding:
    """
    En dataclass som håller information om embeddings, en embedding instans håller både texten som en str 
    samt den embeddade vektorn list[float]. Den har också information om vilken modell som har skapat 
    embedding och vilken chunk i ordningen det är.

    Det kan hända att den här klassen inte behövs, det kanske räcker med list[float] som man får från modellen.
    Men det här kan användas tillsvidare, blir lättare att felsöka med all extra info.
    """
    text: str
    vector: List[float]
    model_name: str
    chunk_index:int