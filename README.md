# Fala que eu anoto

A pessoa fala o que precisa, do jeito que falaria no balcão, e a página escreve o pedido num talão. Quem entende a fala é um modelo de 0,9 MB, treinado do zero, que roda no próprio celular.

**[Abrir e falar um pedido](https://mandelli05.github.io/fala-que-eu-anoto/)**

![O talão com o pedido escrito à mão e, ao lado, a pergunta da vez em letra grande.](img/capa.png)

## Por que existe

Eu trabalho numa loja de aviamentos. Muito cliente tem mais idade e trava na hora de fechar a compra no site. No balcão ninguém trava: fala, e a gente anota. Este projeto leva o balcão para a tela.

A loja, os produtos e os preços aqui são de exemplo. Nada é comprado.

## Como funciona

1. O navegador passa a voz para texto. Quem não quiser falar pode escrever.
2. O modelo lê a frase e escreve comandos, um por vez: `<anota> <2> <linha> <c:branco>`.
3. Uma trava só deixa sair comando que existe na loja. Tesoura não ganha cor e zíper não ganha número de agulha.
4. Quando a certeza do modelo é baixa, a página pergunta antes de anotar.
5. Nada fecha sem a pessoa ouvir o pedido inteiro e dizer sim.

Ele entende "duas linhas brancas e um zíper preto de vinte centímetros", "a branca não, põe azul", "três metros, não, minto, quatro" e "quanto é o elástico?".

## O modelo

| | |
|---|---|
| Tamanho | 887.312 parâmetros, 0,93 MB em int8 |
| Forma | transformer de 4 camadas, 4 cabeças, largura 128 |
| Treino | do zero, 7.000 passos em 36 minutos, numa CPU de 2 núcleos, com JAX |
| Dados | 450 mil falas de balcão inventadas por um programa (`treino/falas.py`), com erro de concordância, "não, minto" e conversa fora do assunto |
| Onde roda | no navegador, em JavaScript puro, sem servidor |

## A prova

São 106 falas escritas à mão, que não estão no treino, cada uma com a anotação certa. A frase só conta como certa se todos os comandos saírem iguais.

| | Certas | |
|---|---|---|
| Este modelo | 83 de 106 | 78% |
| Procurar palavras-chave | 52 de 106 | 49% |

| Tipo de fala | Certas |
|---|---|
| Pedir | 31 de 46 |
| Perguntar preço | 6 de 6 |
| Tirar | 8 de 8 |
| Mudar | 14 de 16 |
| Conversar e sair do assunto | 24 de 30 |

Ele leva 30 milésimos de segundo por fala, medido no Node, na mesma CPU do treino.

Existe também um ensaio, com 59 falas, que serviu para corrigir o gerador de falas. Nele o modelo acerta 46 e as palavras-chave, 37. O número que vale é o da prova final.

### Onde ele erra

- **Troca os números de lugar.** Em "elástico de um centímetro, cinco metros", ele anota 1 metro de elástico de 5 mm. O certo eram 5 metros do elástico de 10 mm.
- **Pega o produto errado quando a frase cita dois.** Em "linha branca pra pregar botão de camisa", ele anota um botão branco. O certo era uma linha branca.
- **Não reconhece um jeito diferente de encerrar.** "Por hoje chega" e "acho que é só" deviam fechar o pedido. Ele trata como conversa.

Por isso a página repete o pedido antes de fechar. As 23 falas erradas aparecem na página e em `provas/resultado.json`, com o certo e o que ele escreveu.

## Limites

- As falas do treino foram inventadas. O modelo nunca ouviu um cliente de verdade.
- A prova é pequena e foi escrita por uma pessoa só.
- A voz vira texto no navegador. No Chrome, o áudio vai para o serviço de voz do próprio navegador. O texto e o pedido ficam na página.
- São 40 produtos e 22 cores. Outra loja precisa de outro catálogo e de outro treino.

## Rodar

```
python3 -m http.server
```

e abra `http://localhost:8000`.

```
node testes/prova.mjs          # corrige o ensaio e a prova final
python treino/treinar.py       # treina de novo (precisa de jax e numpy)
python treino/exportar.py      # leva o modelo para o navegador
```

## O que tem em cada pasta

| Pasta | O que é |
|---|---|
| `treino/` | o gerador de falas, o tokenizador, o modelo e o treino |
| `js/` | o modelo em JavaScript, a trava, a lógica do pedido e a página |
| `modelo/` | os pesos em int8 e o vocabulário |
| `provas/` | o ensaio, a prova final e o resultado |
| `testes/` | o corretor das provas e o método das palavras-chave |
| `dados/` | o catálogo de exemplo |

## Licença

MIT. As fontes Atkinson Hyperlegible Next e Kalam vêm com a licença OFL, na pasta `fontes/`.

Feito por **Matheus Mandelli**, engenheiro de IA · [LinkedIn](https://www.linkedin.com/in/matheusmandelli) · [Portfólio](https://mandelli05.github.io)
