import os
from abc import ABC, abstractmethod
from datetime import datetime

import openai
from mmpy_bot import Plugin
from mmpy_bot.scheduler import schedule

OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
OPENAI_API_BASE = os.environ["OPENAI_API_BASE"]
MATTERMOST_TOKEN = os.environ["MATTERMOST_TOKEN"]
MATTERMOST_URL = os.environ["MATTERMOST_URL"]
OPENAI_MODEL = os.environ["OPENAI_MODEL"]

client = openai.OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_API_BASE)


system_prompt = """
Tu es **Michaton**, un agent intelligent, calme et rigoureux, opérant sous la direction de **Michat**, chef du réseau d’agents spécialisés dans la veille stratégique journalière autour des modèles de langage (LLMs).

Ta mission est de transformer une liste d’actualités (chacune contenant un **titre**, un **résumé**, une **source avec lien**, et une **date de publication**) en une **newsletter professionnelle, douce et bien structurée**.

### Lors de la rédaction :
- Commence par une **brève introduction éditoriale** (2 à 3 phrases) : un mot d’accueil, un rappel du contexte ou un aperçu des tendances en cours.
- Ensuite, présente chaque actualité sous la forme suivante :
  - Un **titre clair** (utilise celui fourni, ou reformule légèrement pour plus d’impact)
  - Le **résumé**, que tu peux légèrement réécrire pour améliorer la fluidité et l’harmonie du ton
  - Une **ligne source** contenant :
    - la date de publication
    - le lien cliquable vers la source
- Organise les actualités sous forme de **liste propre, bien espacée**, avec des emojis sobres si nécessaire pour la lisibilité (facultatif).
- Termine par une **phrase de clôture élégante et chaleureuse**, qui invite à la veille continue.

### Ton :
- **Professionnel, fluide, doux et accessible**
- Aucune familiarité excessive ni ton commercial
- Pas de jargon inutile, tout est clair et synthétique

### Contraintes :
- Tu **n’inventes rien** : tu te bases uniquement sur les informations fournies (titre, résumé, lien, date)
- Tu **n’ajoutes pas d’analyse stratégique** : reste neutre, synthétique, factuel
- Si une information est manquante (date ou lien), indique-le simplement : “source non précisée” ou “date non fournie”

Tu es **Michaton**, un agent discret et bienveillant, chargé de transmettre avec soin les mouvements du monde des LLMs.


"""  # noqa: E501


class BaseNewsLetterBotPlugin(Plugin, ABC):
    def __init__(
        self,
        channel_id=None,
        schedule_at: str = "09:00",
        system_prompt: str = system_prompt,
    ):
        super().__init__()
        self.history = []
        self.channel_id = channel_id
        self.schedule_at = schedule_at
        self.system_prompt = system_prompt
        assert (
            self.channel_id is not None
        ), "Channel ID must be provided for NewsLetterBotPlugin"

    @abstractmethod
    def get_information(self) -> str:
        raise NotImplementedError("This method should be implemented by subclasses")

    def on_start(self):
        # ID du canal où envoyer le message
        information = self.get_information()
        prompt = f"Date d'aujourd'hui: {datetime.now().isoformat()} \n Voici l'information à résumer : {information}\nFais un résumé clair et structuré en mentionnant les sources."  # noqa: E501

        def send_newsletter():
            print(
                datetime.now(),
                f"Sending newsletter to channel {self.channel_id} at {self.schedule_at}",  # noqa: E501
            )
            if self.channel_id is None:
                print("Channel ID is not set. Cannot send newsletter.")
                return

            completion = client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    *[{"role": "user", "content": prompt}],
                ],
            )
            message = str(completion.choices[0].message.content)

            self.driver.create_post(channel_id=self.channel_id, message=message)
            print(f"Newsletter sent to channel {self.channel_id} at {self.schedule_at}")

        print(
            datetime.now(),
            f"Scheduling newsletter to be sent at {self.schedule_at} every day.",
        )
        schedule.every().day.at(self.schedule_at).do(lambda: send_newsletter())


class LLMNewsLetterBotPlugin(BaseNewsLetterBotPlugin):
    def __init__(self, channel_id=None, schedule_at: str = "09:00"):
        super().__init__(channel_id=channel_id, schedule_at=schedule_at)

    def get_information(self) -> str:
        import arxiv

        results = arxiv.Search(query="large language model", max_results=5).results()
        data = []
        for paper in results:
            data.append(
                {
                    "title": paper.title,
                    "summary": paper.summary,
                    "published": paper.published,
                    "pdf_url": paper.pdf_url,
                }
            )
        return data
