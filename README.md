# TP2 — Procurando o Tesouro

Jogo 3D de exploração de uma mina espacial, feito em Python com PyOpenGL, GLUT, OpenCV e uma textura de rocha. A cena usa transformações, iluminação, câmera em perspectiva e primitivas 3D vistas nas aulas de Computação Gráfica.

## Como executar

Instale as dependências e rode o jogo:

```bash
pip install -r requirements.txt
python main.py
```

## Como jogar

- No menu, escolha 2, 3 ou 4 jogadores clicando na opção ou pressionando `2`, `3` ou `4`.
- Escolha a dificuldade clicando em uma opção ou pressionando `F` (fácil), `N` (normal) ou `D` (difícil). As quantidades aparecem no menu.
- Pressione `Enter` e digite o nome de cada jogador. `Enter` avança para o próximo campo; `Tab` também alterna os campos.
- Cada jogador escolhe uma casa inicial usando `W`, `A`, `S`, `D` e confirma com `Enter`. Casas já escolhidas ficam indisponíveis como posição inicial.
- Durante a partida, cada turno permite mover uma casa com `W`, `A`, `S` ou `D`. As setas esquerda e direita giram a câmera; `I` aproxima e `K` afasta.
- A partida termina depois de 36 turnos, distribuídos igualmente entre os jogadores. Na tela final, `R` ou `M` volta ao menu para configurar outra partida.
- `Esc` ou `Q` encerra o jogo.

## Dificuldade e itens

Cada partida distribui 36 itens aleatoriamente entre as casas. Os itens ficam ocultos até serem encontrados, e cada casa aplica seu efeito apenas na primeira descoberta.

| Dificuldade | Diamantes | Detector de metais | Desabamento | Ninho de aranhas |
|---|---:|---:|---:|---:|
| Fácil | 33 | 1 | 1 | 1 |
| Normal | 30 | 2 | 2 | 2 |
| Difícil | 27 | 3 | 3 | 3 |

- Diamante: soma de 1 a 10 quilates à pontuação.
- Detector de metais: acrescenta 3 quilates ao jogador e retira até 3 de cada adversário.
- Desabamento: retira até 7 quilates do jogador quando ele sai da casa.
- Ninho de aranhas: retira até 5 quilates do jogador quando ele sai da casa.

O placar e o ranking final mostram os nomes e as pontuações dos jogadores.

## Arquivos

- `main.py`: regras, distribuição dos itens, renderização 3D, menu, câmera e placares.
- `texturas/rocha.png`: textura usada nas casas do tabuleiro e no planetoide do cenário espacial.
- `requirements.txt`: bibliotecas necessárias.
