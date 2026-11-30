"""Monta o material da aula: o painel de chaves da Loja Aurora e o que a equipe deixou espalhado.

    python3 montar.py            # cria painel.json e material/
    python3 montar.py --de-novo  # apaga os dois e começa do zero

Na loja, hoje é terça, 10 de novembro de 2026. O painel e a checagem usam essa data.
"""
import json
import shutil
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
HOJE = '2026-11-10'

# Valores das chaves: formato da loja do curso, não abrem conta nenhuma.
GW_PUB = 'aurora_pk_live_8mWq2ZtR5vNc7xKb4Lq9V'
GW_SEC = 'aurora_sk_live_Zr4Tq8Wm2Xc6Vb9Nk3LpsIfE'
MAPA = 'aurora_mapa_pub_Q7xR2mWc9Lk4Tz8Vd1Kc'
IA_DESCRICOES = 'aurora_llm_sk_Hv5Qe9Rt2Zm7Ck4Xp6BW8nd'
IA_BRUNO = 'aurora_llm_sk_Mt3Wz8Kq5Vr2Nd7Lc9FuP4a'
IA_ASSIST_VELHA = 'aurora_llm_sk_Pw6Rk1Zt9Mq4Xc2Vn8Lh3Jh6'
IA_ASSIST = 'aurora_llm_sk_Ft8Lw3Qz6Vk1Rm9Xc4NbRk2m'
IA_TRANSCRICAO = 'aurora_llm_sk_Kq2Vz7Mw4Tc9Xr1Ln6DsY5e'
SESSAO = 'Tb4Xq9Lm2Rv7Kc5Wn8Zp3Hs6Df1Gy0Ja4Ue9Mz7e'


def dias(inicio, fim, item, chamadas, custo, ip):
    """Uso diário entre duas datas (inclusive)."""
    from datetime import date, timedelta
    d, f = date.fromisoformat(inicio), date.fromisoformat(fim)
    saida = []
    while d <= f:
        saida.append({'dia': d.isoformat(), 'item': item, 'chamadas': chamadas, 'custo': round(custo, 2), 'ip': ip})
        d += timedelta(days=1)
    return saida


def chave(projeto, provedor, tipo, nome, valor, criada, **extra):
    base = {'projeto': projeto, 'provedor': provedor, 'tipo': tipo, 'nome': nome, 'valor': valor,
            'criada': criada, 'teto': None, 'reset': None, 'validade': None, 'modelos': [], 'ips': [],
            'escopo': [], 'estado': 'ativa', 'revogada_em': None, 'uso': []}
    base.update(extra)
    return base


def painel():
    srv = '198.51.100.20'      # o servidor da loja no host
    estranho = '203.0.113.45'  # ninguém da loja usa esse endereço
    descricoes = dias('2026-10-27', '2026-11-07', 'aurora-mini', 1, 0.25, srv)
    descricoes += [{'dia': '2026-11-08', 'item': 'aurora-max', 'chamadas': 5, 'custo': 7.50, 'ip': estranho},
                   {'dia': '2026-11-09', 'item': 'aurora-max', 'chamadas': 6, 'custo': 9.00, 'ip': estranho},
                   {'dia': '2026-11-09', 'item': 'aurora-mini', 'chamadas': 1, 'custo': 0.25, 'ip': srv}]
    bruno = dias('2026-03-02', '2026-03-20', 'aurora-mini', 2, 0.50, '192.0.2.77')
    bruno += [{'dia': '2026-11-07', 'item': 'aurora-mini', 'chamadas': 1, 'custo': 0.25, 'ip': estranho}]
    return {
        'hoje': HOJE,
        'modelos': {'aurora-mini': 0.25, 'aurora-max': 1.50},
        'acoes_gateway': ['cobrancas:criar', 'cobrancas:ler', 'estornos:criar', 'clientes:ler'],
        'projetos': {
            'site': {'modelos': ['aurora-mini'], 'ips': [srv]},
            'atendimento': {'modelos': ['aurora-mini'], 'ips': [srv]},
            'curso': {'modelos': ['aurora-mini'], 'ips': ['127.0.0.1']},
        },
        'chaves': [
            chave('site', 'gateway', 'pública', 'site', GW_PUB, '2026-09-09'),
            chave('site', 'gateway', 'secreta', 'servidor', GW_SEC, '2026-11-08',
                  uso=dias('2026-11-08', '2026-11-09', 'cobrancas:criar', 14, 0, srv)),
            chave('site', 'mapa', 'pública', 'site', MAPA, '2026-09-02'),
            chave('site', 'ia', 'secreta', 'descricoes', IA_DESCRICOES, '2026-06-01', uso=descricoes),
            chave('site', 'ia', 'secreta', 'bruno', IA_BRUNO, '2025-08-12', uso=bruno),
            chave('atendimento', 'ia', 'secreta', 'assistente', IA_ASSIST_VELHA, '2026-10-06', estado='revogada',
                  revogada_em='2026-11-08', uso=dias('2026-10-06', '2026-11-07', 'aurora-mini', 3, 0.75, srv)),
            chave('atendimento', 'ia', 'secreta', 'assistente', IA_ASSIST, '2026-11-08',
                  uso=dias('2026-11-08', '2026-11-09', 'aurora-mini', 4, 1.00, srv)),
            chave('atendimento', 'ia', 'secreta', 'transcricao-teste', IA_TRANSCRICAO, '2026-05-04',
                  uso=dias('2026-05-04', '2026-05-06', 'aurora-mini', 6, 1.50, '192.0.2.31')),
        ],
    }


SITE = {
    'equipe.md': """# Quem é quem na Loja Aurora

- **Renata**: dona da loja. Aprova gasto e decide o que pode parar.
- **Diego**: cuida do site, do servidor e do deploy.
- **Carla**: cuida do atendimento e do assistente de produtos.
- **Bruno**: freela que montou as descrições automáticas de produto. Trabalhou de agosto de 2025 a março de 2026.
""",
    'servidor.env': f"""# Variáveis do servidor do site (no host, elas ficam como variáveis de ambiente)
PAGAMENTO_CHAVE_SECRETA={GW_SEC}
IA_DESCRICOES_CHAVE={IA_DESCRICOES}
""",
    'host.txt': """Host do site, projeto loja-aurora-site (o que a página de configurações mostra)

Variáveis de ambiente (só os nomes; os valores não aparecem)
  PAGAMENTO_CHAVE_SECRETA   Secret   produção
  IA_DESCRICOES_CHAVE       Config   produção
  PUBLIC_LOJA_NOME          Config   produção e preview

Deploy hooks
  cms-antigo   branch main   criado em 2025-02-10 por Diego   último disparo em 2025-06-30

Tokens de acesso (página de tokens da conta do Diego)
  ci-deploy   escopo: conta inteira (todos os times e projetos)   sem validade   criado em 2025-03-02   último uso em 2026-11-10
""",
    'ci.yml': """# .github/workflows/deploy.yml do repositório loja-aurora-site
name: deploy
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 build.py
      - run: npx vercel deploy --prod --token "$VERCEL_TOKEN"
        env:
          VERCEL_TOKEN: ${{ secrets.VERCEL_TOKEN }}       # o token ci-deploy do Diego
      - run: python3 notas.py --publicar
        env:
          GH_TOKEN: ${{ secrets.RELEASE_TOKEN }}          # o token release-notes do Diego
""",
    'github.txt': """GitHub, o que as configurações mostram (conta do Diego e repositório loja-aurora-site)

Tokens pessoais (Settings > Developer settings > Personal access tokens)
  release-notes   clássico   escopo: repo (todos os repositórios do Diego, leitura e escrita)   sem validade   criado em 2025-03-02   último uso em 2026-11-10

Apps autorizados por OAuth (Settings > Applications > Authorized OAuth Apps)
  Preview Bot     acesso: repositórios (leitura e escrita)   autorizado em 2025-01-15   último uso em 2025-04-02

Colaboradores do repositório loja-aurora-site (Settings > Collaborators)
  diego     admin
  bruno     escrita   convidado em 2025-08-12
""",
    'app.txt': """Anotação do Diego sobre o /admin do site

A senha do /admin está escrita no app.py desde 2019 e nunca mudou. Quem sabe: Diego e Renata.
Troca prevista na aula de autenticação (provedor de login no lugar da senha fixa).
""",
}

ATENDIMENTO = {
    'assistente.env': f"""# .env do assistente de produtos da Carla
IA_CHAVE={IA_ASSIST}
""",
    'notas-carla.txt': f"""Notas da Carla (arquivo no Drive da loja, compartilhado com o Diego)

- 08/11: o Diego trocou a chave do assistente. Guardei aqui para não perder:
  IA_CHAVE={IA_ASSIST}
- maio: testei o TranscreveAI para transcrever áudio de cliente. Criei uma chave do provedor de IA só para ele
  (transcricao-teste) e entrei com a conta Google da loja. Não usei mais depois de 6 de maio.
- A senha da conta contato@ da loja está no caderno. Eu e o Diego usamos todo dia.
""",
    'central.env': f"""# .env da central do cliente (no servidor da loja, ao lado do assistente)
CENTRAL_NOME=Central Aurora
SESSAO_DIAS=14
SESSAO_SEGREDO={SESSAO}
""",
    'central.txt': """Central do cliente, o que o Diego anotou quando ela foi ao ar (em 2024-03-04)

Login
  O cliente entra com e-mail e senha para ver o pedido e pedir troca ou estorno.
  A Carla entra com a conta de atendente, que aprova os estornos.
  Depois do login, a central põe um cookie assinado no navegador. Ele vale 14 dias.
  A central lê o central.env quando sobe. O segredo foi gerado no dia em que ela foi ao ar e nunca mudou.

Quem lê o central.env
  Diego: entra no servidor como admin.
  Carla: sobe as versões novas da central e edita o arquivo quando precisa.

Estornos
  O cliente pede na central e diz para onde vai o dinheiro. A Carla aprova.
  No fim do dia, a Renata paga a fila de aprovados no painel do gateway, olhando só o total.
  Em outubro: 11 estornos, o maior de R$ 389,90. Na pior hora, 3 estornos somando R$ 612,00.
  Todos voltaram para o cartão ou a chave Pix que pagou o pedido.
  Hoje a central não tem limite: aprova qualquer valor, para qualquer destino, a qualquer hora.
""",
    'google.txt': """Conta Google da Carla na loja: apps com acesso à conta (myaccount.google.com/linkedapps)

  TranscreveAI      acesso: ler e enviar e-mail no Gmail; ver e baixar arquivos do Drive   acesso dado em 2026-05-04
  Agenda da Loja    acesso: ver e editar eventos do Google Agenda                          acesso dado em 2026-02-11   (a Carla usou ontem, 09/11)
""",
}


def main():
    alvos = [AQUI / 'painel.json', AQUI / 'material']
    if any(a.exists() for a in alvos):
        if '--de-novo' not in sys.argv:
            print('O material já existe. Para começar do zero, rode: python3 montar.py --de-novo')
            return 1
        for a in alvos:
            shutil.rmtree(a) if a.is_dir() else a.unlink()
    (AQUI / 'painel.json').write_text(json.dumps(painel(), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for pasta, arquivos in (('site', SITE), ('atendimento', ATENDIMENTO)):
        (AQUI / 'material' / pasta).mkdir(parents=True)
        for nome, texto in arquivos.items():
            (AQUI / 'material' / pasta / nome).write_text(texto, encoding='utf-8')
    p = painel()
    ativas = sum(1 for c in p['chaves'] if c['estado'] == 'ativa')
    print(f'painel.json: {len(p["chaves"])} chaves ({ativas} ativas), hoje é {HOJE} na loja')
    for pasta, arquivos in (('site', SITE), ('atendimento', ATENDIMENTO)):
        print(f'material/{pasta}: ' + ', '.join(sorted(arquivos)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
