"""O painel de chaves dos provedores da Loja Aurora: gateway de pagamento, mapa e provedor de IA.

Faz o papel da página de chaves do provedor. Guarda tudo em painel.json, que o montar.py cria.

    python3 painel.py listar [--projeto site]
    python3 painel.py uso --final W8nd
    python3 painel.py revogar --final W8nd
    python3 painel.py nova --provedor ia --projeto curso --nome curso --teto 1 --reset diario \\
        --validade 7 --modelo aurora-mini --ip 127.0.0.1 --gravar curso.env --variavel IA_CHAVE
    python3 painel.py chamar --env curso.env --variavel IA_CHAVE --modelo aurora-mini --chamadas 3

A chave nova vai direto para o arquivo. Ela nunca aparece na tela: só os 4 últimos caracteres.
O chamar faz o papel do seu programa: lê a chave do arquivo e pede ao provedor.
"""
import argparse
import hashlib
import json
import statistics
import string
import sys
from datetime import date, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PREFIXOS = {'gateway': 'aurora_sk_live_', 'ia': 'aurora_llm_sk_'}
NOMES = {'gateway': 'gateway de pagamento', 'ia': 'provedor de IA', 'mapa': 'mapa'}
RESETS = {'diario': 'por dia', 'semanal': 'por semana', 'mensal': 'por mês', 'nenhum': 'no total'}


def dinheiro(v):
    return 'US$ ' + f'{v:.2f}'.replace('.', ',')


def mascarar(valor):
    return valor[:valor.rfind('_') + 1] + '…' + valor[-4:]


def carregar(caminho):
    if not caminho.exists():
        sys.exit('Não achei painel.json. Rode python3 montar.py antes.')
    return json.loads(caminho.read_text(encoding='utf-8'))


def salvar(caminho, painel):
    caminho.write_text(json.dumps(painel, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def teto_txt(c):
    if c['tipo'] == 'pública':
        return '-'
    if c['provedor'] != 'ia':
        return 'não tem'
    return 'sem teto' if c['teto'] is None else f'{dinheiro(c["teto"])} {RESETS[c["reset"]]}'


def ultimo_uso(c):
    if c['tipo'] == 'pública':
        return '-'
    dias = [u['dia'] for u in c['uso']]
    return max(dias) if dias else 'nunca'


def achar(painel, final):
    alvo = [c for c in painel['chaves'] if c['valor'].endswith(final)]
    if len(alvo) != 1:
        print(f'{len(alvo)} chaves terminam em {final}. Use os 4 últimos caracteres de uma chave só.')
        return None
    return alvo[0]


def listar(painel, args):
    print(f'Hoje na loja: {painel["hoje"]}')
    print(f'{"projeto":12} {"provedor":8} {"nome":18} {"chave":24} {"criada":11} {"teto":20} {"validade":12} {"último uso":11} estado')
    for c in painel['chaves']:
        if args.projeto and c['projeto'] != args.projeto:
            continue
        estado = c['estado'] + (f' em {c["revogada_em"]}' if c.get('revogada_em') else '')
        validade = '-' if c['tipo'] == 'pública' else (c['validade'] or 'sem validade')
        print(f'{c["projeto"]:12} {c["provedor"]:8} {c["nome"]:18} {mascarar(c["valor"]):24} {c["criada"]:11} '
              f'{teto_txt(c):20} {validade:12} {ultimo_uso(c):11} {estado}')
    return 0


def uso(painel, args):
    c = achar(painel, args.final)
    if c is None:
        return 1
    hoje = date.fromisoformat(painel['hoje'])
    inicio = hoje - timedelta(days=args.dias)
    proj = painel['projetos'].get(c['projeto'], {'modelos': [], 'ips': []})
    print(f'Uso de {mascarar(c["valor"])} ({NOMES[c["provedor"]]}, projeto {c["projeto"]}, nome {c["nome"]}), '
          f'de {(inicio + timedelta(days=1)).isoformat()} a {hoje.isoformat()}:')
    linhas = sorted([u for u in c['uso'] if u['dia'] > inicio.isoformat()], key=lambda u: (u['dia'], u['item']))
    if not linhas:
        print('  nenhuma chamada no período')
    for u in linhas:
        print(f'  {u["dia"]}  {u["item"]:16} {u["chamadas"]:3} chamada(s)  {dinheiro(u["custo"]):>10}  de {u["ip"]}')
    sinais = []
    if c['provedor'] == 'ia':
        fora = sorted({u['item'] for u in linhas if u['item'] not in proj['modelos']})
        for m in fora:
            dias_m = sorted({u['dia'] for u in linhas if u['item'] == m})
            sinais.append(f'modelo que o projeto {c["projeto"]} não usa: {m}, em {len(dias_m)} dia(s), desde {dias_m[0]}')
        # O dia típico sai dos últimos 30 dias, mesmo quando a lista mostra menos.
        base = (hoje - timedelta(days=30)).isoformat()
        por_dia = {}
        for u in c['uso']:
            if u['dia'] > base:
                por_dia[u['dia']] = por_dia.get(u['dia'], 0) + u['custo']
        if len(por_dia) >= 3:
            mediana = statistics.median(por_dia.values())
            for dia, total in sorted(por_dia.items()):
                if dia > inicio.isoformat() and mediana > 0 and total > 3 * mediana:
                    sinais.append(f'gasto fora da curva em {dia}: {dinheiro(total)}, mais de 3 vezes o dia típico ({dinheiro(mediana)})')
    ips = sorted({u['ip'] for u in linhas if u['ip'] not in proj['ips']})
    for ip in ips:
        sinais.append(f'chamada de um IP que o projeto não usa: {ip}')
    todos = sorted(u['dia'] for u in c['uso'])
    for antes, depois in zip(todos, todos[1:]):
        parada = (date.fromisoformat(depois) - date.fromisoformat(antes)).days
        if parada > 30 and depois > inicio.isoformat():
            n = sum(u['chamadas'] for u in c['uso'] if u['dia'] == depois)
            sinais.append(f'a chave voltou a ser usada em {depois} ({n} chamada(s)) depois de {parada} dias parada')
    if sinais:
        print('Sinais de chave vazada:')
        for s in sinais:
            print('  - ' + s)
        return 1
    print('Nenhum sinal de chave vazada no período.')
    return 0


def revogar(painel, args):
    c = achar(painel, args.final)
    if c is None:
        return 1
    if c['tipo'] == 'pública':
        print(f'{mascarar(c["valor"])} é pública. Ela não abre nada sozinha; o painel não revoga chave pública.')
        return 1
    if c['estado'] == 'revogada':
        print(f'{mascarar(c["valor"])} já estava revogada em {c["revogada_em"]}.')
        return 0
    c['estado'], c['revogada_em'] = 'revogada', painel['hoje']
    print(f'Revogada: {mascarar(c["valor"])} ({NOMES[c["provedor"]]}, {c["nome"]}). Quem tiver uma cópia dela não consegue mais usar.')
    return 0


def nova(painel, args):
    destino = Path(args.gravar)
    if not destino.parent.is_dir():
        print(f'A pasta de {destino} não existe.')
        return 1
    if args.projeto not in painel['projetos']:
        print(f'O projeto {args.projeto} não existe. Projetos: {", ".join(painel["projetos"])}.')
        return 1
    if args.provedor == 'gateway' and (args.teto is not None or args.modelo):
        print('O gateway de pagamento não tem teto de gasto nem modelo. Para limitar, use --escopo e --ip.')
        return 1
    if args.provedor == 'ia' and args.escopo:
        print('No provedor de IA, o escopo é o modelo: use --modelo.')
        return 1
    if args.teto is not None and args.teto <= 0:
        print('O teto precisa ser maior que zero.')
        return 1
    if args.validade is not None and args.validade < 1:
        print('A validade é em dias, a partir de hoje, e precisa ser pelo menos 1.')
        return 1
    errados = [m for m in args.modelo if m not in painel['modelos']]
    errados += [a for a in args.escopo if a not in painel['acoes_gateway']]
    if errados:
        print(f'Não conheço: {", ".join(errados)}. Modelos: {", ".join(painel["modelos"])}. '
              f'Ações do gateway: {", ".join(painel["acoes_gateway"])}.')
        return 1
    # A chave nasce do projeto, do nome e de quantas já existiram com esse nome: cada pedido gera uma diferente.
    irmas = sum(1 for k in painel['chaves'] if (k['projeto'], k['provedor'], k['nome']) == (args.projeto, args.provedor, args.nome))
    base = hashlib.sha256(f'{args.projeto}|{args.provedor}|{args.nome}|{irmas}'.encode()).digest()
    letras = string.ascii_letters + string.digits
    valor = PREFIXOS[args.provedor] + ''.join(letras[b % len(letras)] for b in base[:24])
    hoje = date.fromisoformat(painel['hoje'])
    validade = (hoje + timedelta(days=args.validade)).isoformat() if args.validade else None
    c = {'projeto': args.projeto, 'provedor': args.provedor, 'tipo': 'secreta', 'nome': args.nome, 'valor': valor,
         'criada': painel['hoje'], 'teto': args.teto, 'reset': args.reset if args.teto is not None else None,
         'validade': validade, 'modelos': args.modelo, 'ips': args.ip, 'escopo': args.escopo,
         'estado': 'ativa', 'revogada_em': None, 'uso': []}
    painel['chaves'].append(c)
    linhas = destino.read_text(encoding='utf-8').splitlines() if destino.exists() else []
    linhas = [l for l in linhas if not l.strip().startswith(args.variavel + '=')] + [f'{args.variavel}={valor}']
    destino.write_text('\n'.join(linhas) + '\n', encoding='utf-8')
    limites = []
    if args.provedor == 'ia':
        limites.append('teto ' + teto_txt(c) if args.teto is not None else 'sem teto')
    limites.append(f'vale até {validade}' if validade else 'sem validade')
    if args.modelo:
        limites.append('só ' + ', '.join(args.modelo))
    if args.escopo:
        limites.append('só ' + ', '.join(args.escopo))
    if args.ip:
        limites.append('só do IP ' + ', '.join(args.ip))
    print(f'Chave nova do {NOMES[args.provedor]} «{args.nome}», projeto {args.projeto} (final {valor[-4:]}): {"; ".join(limites)}.')
    print(f'Gravada em {destino} como {args.variavel}.')
    faltas = []
    if args.provedor == 'ia' and args.teto is None:
        faltas.append('sem teto de gasto')
    if validade is None:
        faltas.append('sem validade')
    if not (args.modelo or args.escopo):
        faltas.append('pode tudo (sem --modelo ou --escopo)')
    if not args.ip:
        faltas.append('aceita chamada de qualquer IP')
    if faltas:
        print('Atenção: ' + '; '.join(faltas) + '.')
    return 0


def ler_chave(arquivo, variavel):
    caminho = Path(arquivo)
    if not caminho.exists():
        return None
    for linha in caminho.read_text(encoding='utf-8').splitlines():
        if linha.strip().startswith(variavel + '='):
            return linha.split('=', 1)[1].strip()
    return None


def chamar(painel, args):
    if args.daqui < 0 or args.chamadas < 1:
        print('Use --daqui 0 ou mais e --chamadas 1 ou mais.')
        return 1
    valor = ler_chave(args.env, args.variavel)
    if not valor:
        print(f'Não achei {args.variavel} em {args.env}.')
        return 1
    alvo = [c for c in painel['chaves'] if c['valor'] == valor]
    quando = date.fromisoformat(painel['hoje']) + timedelta(days=args.daqui)
    item = args.acao or args.modelo
    rotulo = f'{args.chamadas} chamada(s) em {quando.isoformat()} ({item}, do IP {args.ip}) com {mascarar(valor)}'
    if not alvo:
        print(f'{rotulo}: recusadas, chave desconhecida.')
        return 1
    c = alvo[0]
    motivo = None
    if c['estado'] == 'revogada':
        motivo = f'chave revogada em {c["revogada_em"]}'
    elif c['validade'] and quando.isoformat() > c['validade']:
        motivo = f'chave venceu em {c["validade"]}'
    elif c['ips'] and args.ip not in c['ips']:
        motivo = f'o IP {args.ip} não está na lista da chave ({", ".join(c["ips"])})'
    elif c['provedor'] == 'ia' and not args.modelo:
        motivo = 'falta o --modelo'
    elif c['provedor'] == 'gateway' and not args.acao:
        motivo = 'falta a --acao'
    elif c['provedor'] == 'ia' and args.modelo not in painel['modelos']:
        motivo = f'o modelo {args.modelo} não existe'
    elif c['provedor'] == 'ia' and c['modelos'] and args.modelo not in c['modelos']:
        motivo = f'a chave só pode usar {", ".join(c["modelos"])}'
    elif c['provedor'] == 'gateway' and c['escopo'] and args.acao not in c['escopo']:
        motivo = f'a chave só pode {", ".join(c["escopo"])}'
    if motivo:
        print(f'{rotulo}: recusadas, {motivo}.')
        return 1
    preco = painel['modelos'][args.modelo] if c['provedor'] == 'ia' else 0
    aceitas = args.chamadas
    if c['teto'] is not None:
        gasto = gasto_no_periodo(c, quando)
        aceitas = 0
        while aceitas < args.chamadas and gasto + preco * (aceitas + 1) <= c['teto'] + 1e-9:
            aceitas += 1
    # Chamada simulada no futuro (--daqui) não entra no uso: o painel só mostra o que já aconteceu.
    if aceitas and args.daqui == 0:
        c['uso'].append({'dia': quando.isoformat(), 'item': item, 'chamadas': aceitas,
                         'custo': round(preco * aceitas, 2), 'ip': args.ip})
    if aceitas == args.chamadas:
        print(f'{rotulo}: todas aceitas, {dinheiro(preco * aceitas)}.')
        return 0
    gasto = gasto_no_periodo(c, quando)
    print(f'{rotulo}: {aceitas} aceita(s), {args.chamadas - aceitas} recusada(s): '
          f'teto de {teto_txt(c)} atingido (gasto {dinheiro(gasto)}).')
    return 1


def gasto_no_periodo(c, quando):
    if c['reset'] == 'diario':
        inicio = quando
    elif c['reset'] == 'semanal':
        inicio = quando - timedelta(days=quando.weekday())
    elif c['reset'] == 'mensal':
        inicio = quando.replace(day=1)
    else:
        inicio = date.min
    return sum(u['custo'] for u in c['uso'] if inicio.isoformat() <= u['dia'] <= quando.isoformat())


def main():
    parser = argparse.ArgumentParser(description='Painel de chaves dos provedores da Loja Aurora.')
    parser.add_argument('--painel', default=str(AQUI / 'painel.json'))
    sub = parser.add_subparsers(dest='comando', required=True)
    l = sub.add_parser('listar', help='mostra as chaves, mascaradas, com teto, validade e último uso')
    l.add_argument('--projeto')
    u = sub.add_parser('uso', help='mostra o uso de uma chave e os sinais de chave vazada')
    u.add_argument('--final', required=True)
    u.add_argument('--dias', type=int, default=14)
    r = sub.add_parser('revogar', help='revoga a chave que termina com os 4 caracteres')
    r.add_argument('--final', required=True)
    n = sub.add_parser('nova', help='cria chave secreta e grava no arquivo, sem mostrar')
    n.add_argument('--provedor', choices=sorted(PREFIXOS), required=True)
    n.add_argument('--projeto', required=True)
    n.add_argument('--nome', required=True)
    n.add_argument('--teto', type=float, help='teto de gasto em dólar (só provedor de IA)')
    n.add_argument('--reset', choices=sorted(RESETS), default='diario', help='quando o teto zera (padrão: diario)')
    n.add_argument('--validade', type=int, help='dias até a chave vencer')
    n.add_argument('--modelo', action='append', default=[], help='modelo que a chave pode usar (repita para mais de um)')
    n.add_argument('--escopo', action='append', default=[], help='ação do gateway que a chave pode fazer (repita)')
    n.add_argument('--ip', action='append', default=[], help='IP de onde a chave pode ser usada (repita)')
    n.add_argument('--gravar', required=True, help='o arquivo .env que recebe a chave')
    n.add_argument('--variavel', required=True, help='o nome da variável no arquivo')
    c = sub.add_parser('chamar', help='faz o papel do seu programa: lê a chave do arquivo e chama o provedor')
    c.add_argument('--env', required=True, help='o arquivo .env de onde a chave é lida')
    c.add_argument('--variavel', default='IA_CHAVE')
    c.add_argument('--modelo')
    c.add_argument('--acao', help='ação do gateway, como cobrancas:criar')
    c.add_argument('--chamadas', type=int, default=1)
    c.add_argument('--ip', default='127.0.0.1', help='de onde vem a chamada (padrão: o seu computador)')
    c.add_argument('--daqui', type=int, default=0, help='simula a chamada daqui a N dias (não entra no uso)')
    args = parser.parse_args()
    caminho = Path(args.painel)
    painel = carregar(caminho)
    funcao = {'listar': listar, 'uso': uso, 'revogar': revogar, 'nova': nova, 'chamar': chamar}[args.comando]
    codigo = funcao(painel, args)
    if args.comando in ('revogar', 'nova', 'chamar'):
        salvar(caminho, painel)
    return codigo


if __name__ == '__main__':
    sys.exit(main())
