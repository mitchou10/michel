from michel.providers import CHATTING, HEARING, PROVIDERS, SPEAKING, find


def test_every_provider_is_usable_and_local_ones_come_first():
    assert all(p.chats or p.hears or p.speaks for p in PROVIDERS)
    for among in (CHATTING, HEARING, SPEAKING):
        places = [p.local for p in among]
        assert places == sorted(places, reverse=True)
        assert len({p.address for p in among}) == len(among)
        assert len({p.name for p in among}) == len(among)
    for provider in PROVIDERS:
        assert provider.local or provider.address.startswith("https://")
        assert not provider.address.endswith("/")


def test_a_provider_is_found_by_its_address():
    ollama = find("http://localhost:11434/v1/", CHATTING)
    assert ollama and ollama.name == "Ollama"
    assert find("http://localhost:11434/v1", HEARING) is None
    for address in ("", "http://localhost:9999/v1", "https://api.openai.com.x/v1"):
        assert find(address, PROVIDERS) is None


def test_about_says_what_was_not_tried():
    for provider in PROVIDERS:
        lines = provider.about.splitlines()
        assert ("Sur ta machine" in lines[0]) is provider.local
        assert ("Pas encore essayé avec Michel" in lines) is not provider.tried
