"""Checa um inventário de credenciais (CSV) e diz o que falta.

    python3 checar_inventario.py meu-inventario.csv
    python3 checar_inventario.py inventario-site.csv --painel painel.json --projeto site

Colunas, nessa ordem (o inventario-modelo.csv já vem com elas):
credencial, tipo, dono, escopo, teto, validade, onde_esta, ultimo_uso, ultima_revisao, decisao, motivo

Com --painel, ele também compara o inventário com o painel de chaves da loja.
Sai com 1 quando acha problema e com 0 quando o inventário está em dia.
"""
import argparse
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

COLUNAS = ['credencial', 'tipo', 'dono', 'escopo', 'teto', 'validade', 'onde_esta',
           'ultimo_uso', 'ultima_revisao', 'decisao', 'motivo']
DECISOES = ('manter', 'trocar', 'revogar', 'revogada')
DONO_VAGO = {'equipe', 'todos', 'todo mundo', 'ninguém', 'ninguem', '?', 'não sei', 'nao sei', 'time', 'loja', 'ti'}
DIAS_REVISAO = 90
DIAS_SEM_USO = 90
# Valor de chave: prefixo com sublinhado seguido de um trecho longo, ou um trecho longo com letra e número.
VALOR = re.compile(r'\b[A-Za-z0-9]+_[A-Za-z0-9_]*[A-Za-z0-9]{12,}\b|\b(?=[A-Za-z0-9_\-]*\d)(?=[A-Za-z0-9_\-]*[a-z])(?=[A-Za-z0-9_\-]*[A-Z])[A-Za-z0-9_\-]{20,}\b')
FINAL = re.compile(r'(?:…|final\s+)([A-Za-z0-9]{4})\b')


def data(texto):
    try:
        return date.fromisoformat(texto.strip())
    except ValueError:
        return None


def numero(texto):
    m = re.search(r'\d+(?:[.,]\d+)?', texto)
    return float(m.group(0).replace(',', '.')) if m else None


def mascarar(texto):
    """Nunca repete um valor de chave na tela: fica o começo e os 4 últimos caracteres."""
    return VALOR.sub(lambda m: m.group(0)[:m.group(0).rfind('_') + 1] + '…' + m.group(0)[-4:], texto)


def checar_linha(n, l, hoje, problemas, trocar):
    nome = f'linha {n}, {mascarar(l["credencial"]) or "sem nome"}'
    vazias = [c for c in COLUNAS[:-1] if not l[c].strip()]
    if vazias:
        problemas.append(f'{nome}: falta preencher {", ".join(vazias)}')
    for coluna in COLUNAS:
        if VALOR.search(l[coluna]):
            problemas.append(f'{nome}: a coluna {coluna} parece ter o valor de uma chave; anote só o nome e os 4 últimos caracteres')
    publica = 'públic' in l['tipo'].lower() or 'public' in l['tipo'].lower()
    decisao = l['decisao'].strip().lower()
    motivo = l['motivo'].strip()
    if decisao and decisao not in DECISOES:
        problemas.append(f'{nome}: decisão «{mascarar(l["decisao"])}»; use manter, trocar, revogar ou revogada')
    if decisao == 'revogar':
        problemas.append(f'{nome}: a decisão é revogar e ainda não foi feito; revogue e mude para revogada')
    if decisao == 'trocar':
        if motivo:
            trocar.append(f'{nome}: {mascarar(motivo)}')
        else:
            problemas.append(f'{nome}: trocar pelo quê, e quando? Escreva no motivo')
    if l['dono'].strip().lower() in DONO_VAGO:
        problemas.append(f'{nome}: o dono é «{mascarar(l["dono"])}»; anote o nome de uma pessoa')
    revisao = data(l['ultima_revisao'])
    if l['ultima_revisao'].strip() and revisao is None:
        problemas.append(f'{nome}: última revisão «{mascarar(l["ultima_revisao"])}» não é uma data (use AAAA-MM-DD)')
    elif revisao and revisao > hoje:
        problemas.append(f'{nome}: a última revisão {revisao} é depois de hoje ({hoje})')
    elif revisao and (hoje - revisao).days > DIAS_REVISAO:
        problemas.append(f'{nome}: a última revisão foi há {(hoje - revisao).days} dias; revise de novo')
    validade = l['validade'].strip().lower()
    vence = data(validade)
    if validade and vence is None and validade != 'sem validade':
        problemas.append(f'{nome}: validade «{mascarar(l["validade"])}»; use uma data AAAA-MM-DD ou «sem validade»')
    if vence and vence < hoje and decisao != 'revogada':
        problemas.append(f'{nome}: venceu em {vence} e continua como {decisao or "sem decisão"}; apague no provedor e marque revogada')
    if validade == 'sem validade' and decisao == 'manter' and not publica and not motivo:
        problemas.append(f'{nome}: fica sem validade; diga no motivo por que, ou troque por uma que vence')
    uso = l['ultimo_uso'].strip().lower()
    usado = data(uso)
    if uso and usado is None and uso not in ('nunca', 'não sei', 'nao sei'):
        problemas.append(f'{nome}: último uso «{mascarar(l["ultimo_uso"])}»; use AAAA-MM-DD, nunca ou não sei')
    if decisao in ('manter', 'trocar'):
        if uso == 'nunca' or (usado and (hoje - usado).days > DIAS_SEM_USO):
            quando = 'nunca foi usada' if uso == 'nunca' else f'ninguém usa desde {usado}'
            problemas.append(f'{nome}: {quando}; revogue')
        elif uso in ('não sei', 'nao sei'):
            problemas.append(f'{nome}: último uso desconhecido; pergunte ao dono ou veja no painel do provedor antes de manter')
    return decisao


def checar_painel(linhas, painel, projeto, problemas):
    chaves = [c for c in painel['chaves'] if c['tipo'] != 'pública' and (not projeto or c['projeto'] == projeto)]
    por_final = {}
    for n, l in linhas:
        for f in FINAL.findall(l['credencial']):
            por_final.setdefault(f, []).append((n, l))
    for c in chaves:
        final = c['valor'][-4:]
        rotulo = f'{c["valor"][:c["valor"].rfind("_") + 1]}…{final} ({c["projeto"]}, {c["nome"]})'
        achadas = por_final.get(final, [])
        if not achadas:
            if c['estado'] == 'ativa':
                problemas.append(f'painel: chave ativa fora do inventário: {rotulo}')
            continue
        n, l = achadas[0]
        decisao = l['decisao'].strip().lower()
        if c['estado'] == 'ativa' and decisao == 'revogada':
            problemas.append(f'linha {n}: o inventário diz revogada, mas {rotulo} continua ativa no painel')
        if c['estado'] == 'revogada' and decisao in ('manter', 'trocar'):
            problemas.append(f'linha {n}: o inventário diz {decisao}, mas {rotulo} foi revogada em {c["revogada_em"]}')
        if c['provedor'] == 'ia':
            teto = numero(l['teto'])
            if c['teto'] is None and teto is not None:
                problemas.append(f'linha {n}: o inventário diz teto {mascarar(l["teto"])}, mas {rotulo} não tem teto no painel')
            if c['teto'] is not None and (teto is None or abs(teto - c['teto']) > 0.001):
                problemas.append(f'linha {n}: o painel diz teto de US$ {c["teto"]:.2f} para {rotulo}; o inventário diz «{mascarar(l["teto"])}»')
        validade = l['validade'].strip().lower()
        if (c['validade'] or 'sem validade') != validade:
            problemas.append(f'linha {n}: o painel diz validade {c["validade"] or "sem validade"} para {rotulo}; o inventário diz «{mascarar(l["validade"])}»')
        if c['estado'] == 'ativa' and c['provedor'] == 'ia' and (c['teto'] is None or c['validade'] is None):
            falta = ' e '.join(x for x, v in (('teto', c['teto']), ('validade', c['validade'])) if v is None)
            problemas.append(f'painel: {rotulo} está ativa sem {falta}; troque por uma chave com limites')


def main():
    parser = argparse.ArgumentParser(description='Checa um inventário de credenciais.')
    parser.add_argument('inventario')
    parser.add_argument('--painel', help='o painel.json da loja, para comparar')
    parser.add_argument('--projeto', help='só as chaves desse projeto do painel')
    parser.add_argument('--hoje', help='a data de hoje (AAAA-MM-DD); com --painel, vale a data da loja')
    args = parser.parse_args()
    caminho = Path(args.inventario)
    if not caminho.exists():
        print(f'Não achei {caminho}. Copie o inventario-modelo.csv e preencha.')
        return 1
    painel = json.loads(Path(args.painel).read_text(encoding='utf-8')) if args.painel else None
    hoje = data(args.hoje) if args.hoje else (data(painel['hoje']) if painel else date.today())
    if hoje is None:
        print('--hoje precisa ser uma data AAAA-MM-DD.')
        return 1
    with caminho.open(encoding='utf-8', newline='') as f:
        leitor = csv.reader(f)
        cabecalho = [c.strip() for c in next(leitor, [])]
        if cabecalho != COLUNAS:
            print('As colunas precisam ser, nessa ordem: ' + ','.join(COLUNAS))
            return 1
        linhas = []
        for n, valores in enumerate(leitor, start=2):
            if not any(v.strip() for v in valores):
                continue
            if len(valores) != len(COLUNAS):
                print(f'Linha {n}: {len(valores)} colunas, esperava {len(COLUNAS)}. Texto com vírgula vai entre aspas.')
                return 1
            linhas.append((n, dict(zip(COLUNAS, valores))))
    problemas, trocar, contagem = [], [], {d: 0 for d in DECISOES}
    for n, l in linhas:
        d = checar_linha(n, l, hoje, problemas, trocar)
        if d in contagem:
            contagem[d] += 1
    if painel:
        checar_painel(linhas, painel, args.projeto, problemas)
    origem = f'; painel: projeto {args.projeto}' if painel and args.projeto else ('; painel: todos os projetos' if painel else '')
    print(f'{caminho.name}: {len(linhas)} credencial(is) (hoje: {hoje}{origem})')
    if not linhas:
        problemas.append('o inventário está vazio')
    if problemas:
        print('Problemas:')
        for p in problemas:
            print('  - ' + p)
    if trocar:
        print('A trocar:')
        for t in trocar:
            print('  - ' + t)
    resumo = f'{contagem["manter"]} manter, {contagem["trocar"]} trocar, {contagem["revogada"]} revogada(s)'
    print(f'Resumo: {resumo}. ' + (f'{len(problemas)} problema(s).' if problemas else 'Nenhum problema.'))
    return 1 if problemas else 0


if __name__ == '__main__':
    sys.exit(main())
