# TP2 — Procurando o Tesouro

Jogo 3D de exploração de uma mina, feito em Python com PyOpenGL, GLUT, OpenCV e uma textura de rocha. A cena usa transformações, iluminação, câmera em perspectiva e primitivas 3D vistas nas aulas de Computação Gráfica.

## Como executar

Instale as dependências e rode o jogo:

```bash
pip install -r requirements.txt
python main.py
```

## Como jogar

- No menu, escolha 2, 3 ou 4 jogadores clicando na opção ou pressionando `2`, `3` ou `4`. Pressione `Enter` para iniciar.
- No primeiro turno de cada jogador, pressione `Enter` para entrar pela sua posição inicial.
- Depois, use `W`, `A`, `S`, `D` ou as setas para avançar uma casa por turno. A casa precisa ser vizinha e estar dentro da mina.
- A partida termina após 36 jogadas: cada jogador recebe a mesma quantidade de turnos.
- `J` e `L` giram a câmera. `I` aproxima e `K` afasta. `M` volta ao menu e `Esc` encerra.
- Na tela final, `R` começa outra partida com o mesmo número de jogadores.

## Regras da mina

O tabuleiro tem 6 por 6 casas. Cada partida distribui 30 diamantes de 1 a 10 quilates, duas pistas, dois túneis sem saída e dois esconderijos secretos. Os itens só aparecem quando alguém entra na casa. Cada item dá pontuação apenas na primeira descoberta; visitas seguintes deixam a marca do jogador na casa.

- Diamante: soma seus quilates à pontuação.
- Pista: acrescenta 3 quilates.
- Túnel sem saída: ao sair da casa, remove até 10 quilates do jogador.
- Esconderijo secreto: deixa o jogador invisível até seu próximo turno e remove até 5 quilates de cada adversário.

O placar durante a partida e o ranking final ordenam os jogadores pela pontuação.

## Arquivos

- `main.py`: tabuleiro, regras, renderização 3D, menu, câmera e placares.
- `texturas/rocha.png`: textura usada no chão e nas casas da mina.
- `requirements.txt`: bibliotecas necessárias.
