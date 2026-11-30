# 04. O ciclo de vida da credencial

Os comandos da aula partem desta pasta. Você precisa do Python (3.9 ou mais novo). No Windows, troque `python3` por `py`.

```
python3 montar.py            # cria painel.json e material/
python3 montar.py --de-novo  # apaga os dois e começa do zero
```

Na loja, hoje é terça, 10 de novembro de 2026. O painel e a checagem usam essa data, para a sua saída bater com a da aula. No seu inventário de verdade, a checagem usa a data do seu computador.

## O que tem aqui

| Arquivo | O que faz |
|---|---|
| `montar.py` | cria o painel de chaves da loja e a pasta `material/`, com o que a equipe deixou espalhado: notas, o arquivo do CI, as páginas do host, do GitHub e da conta Google, e a central do cliente |
| `painel.py` | faz o papel da página de chaves dos provedores. `listar`, `uso` (o gasto por dia e os sinais de chave vazada), `nova` (com teto, validade, modelo, escopo e IP), `revogar` e `chamar`, que faz o papel do seu programa usando a chave |
| `checar_inventario.py` | checa um inventário em CSV e diz o que falta; com `--painel`, compara com o painel da loja |
| `inventario-modelo.csv` | o cabeçalho do inventário, para copiar |
| `exemplos/` | o rascunho e o inventário final do site, os dois da aula |
| `minhas-respostas.md` | onde você responde o exercício |

## O painel

```
python3 painel.py listar --projeto site
python3 painel.py uso --final W8nd --dias 5
python3 painel.py nova --provedor ia --projeto curso --nome curso --teto 1 --reset diario \
    --validade 7 --modelo aurora-mini --ip 127.0.0.1 --gravar curso.env --variavel IA_CHAVE
python3 painel.py chamar --env curso.env --modelo aurora-mini --chamadas 3
python3 painel.py revogar --final XXXX
```

A chave nova vai direto para o arquivo do `--gravar`. Na tela aparecem só os 4 últimos caracteres. O `chamar` lê a chave desse arquivo, como o seu programa faria. Com `--ip`, ele finge que a chamada vem de outro endereço; com `--daqui 8`, finge que é daqui a oito dias. Chamada com `--daqui` não entra no uso.

No provedor de IA da loja, o `aurora-mini` custa US$ 0,25 por chamada e o `aurora-max`, US$ 1,50. O IP `198.51.100.20` é o servidor da loja; `127.0.0.1` é o seu computador. As chaves do painel são da loja do curso e não abrem conta nenhuma. Mesmo assim, trate como de verdade: nada de colar no chat nem mostrar na tela.

No Windows, troque a barra invertida do fim da linha por um acento grave (`` ` ``) no PowerShell, ou escreva o comando numa linha só.

## O inventário

Copie o modelo e abra no editor de texto ou na planilha (salvando como CSV):

```
cp inventario-modelo.csv meu-inventario.csv          # macOS e Linux
copy inventario-modelo.csv meu-inventario.csv        # Windows
python3 checar_inventario.py meu-inventario.csv
```

| Coluna | O que vai |
|---|---|
| `credencial` | o nome e, se for chave, os 4 últimos caracteres: `chave de IA do assistente …A1b2`. Nunca o valor |
| `tipo` | chave secreta, chave pública, token, oauth, webhook, acesso, senha |
| `dono` | uma pessoa, com nome. "Equipe" não é dono |
| `escopo` | o que ela consegue fazer |
| `teto` | o teto de gasto, como `"US$ 2,00 por dia"`, ou `não tem` |
| `validade` | a data em que vence (`2027-02-08`) ou `sem validade` |
| `onde_esta` | todos os lugares em que ela está guardada |
| `ultimo_uso` | a data, `nunca` ou `não sei` |
| `ultima_revisao` | o dia em que alguém olhou essa linha |
| `decisao` | `manter`, `trocar`, `revogar` ou `revogada` |
| `motivo` | por que; obrigatório em `trocar` e em `manter` sem validade |

Texto com vírgula vai entre aspas, como `"US$ 2,00 por dia"`. A planilha faz isso sozinha quando você salva como CSV.

A checagem reclama de: coluna vazia, valor de chave no arquivo, dono vago, revisão com mais de 90 dias, coisa vencida ainda ativa, `revogar` que ainda não foi feito e credencial que ninguém usa há mais de 90 dias marcada como `manter`. Com `--painel painel.json --projeto site`, ela reclama também de chave ativa do painel que ficou fora do inventário e de teto ou validade diferentes do painel.

## Ajuda

Deixe um comentário na aula com o objetivo, o comando, a saída e o que já tentou. Troque qualquer chave por `...` antes de colar, e não cole o seu inventário de verdade.
