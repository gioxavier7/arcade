from app.integrations.rawg.rawg_client import RawgClient
from app.integrations.rawg.rawg_mapper import RawgMapper

client = RawgClient()

print("Buscando jogos na RAWG...")

results = client.search_games("The Witcher 3", page_size=5)

if not results["results"]:
    print("Nenhum jogo encontrado.")
    raise SystemExit

rawg_game = results["results"][0]

print(f"\nJogo encontrado: {rawg_game['name']}")
print("Buscando detalhes completos...")

details = client.get_game_details(rawg_game["id"])

game = RawgMapper.to_game(details)

print("\nJogo convertido para entidade Game:")
print(game.get_details())
