import pandas as pd
import random
import copy
import time
from io import StringIO
from collections import defaultdict

# Leitura do arquivo
def carregar_arquivo_unico(path):

    with open(path, "r", encoding="utf-8") as f:

        linhas = [
            linha.strip()
            for linha in f.readlines()
        ]

    blocos = []

    bloco_atual = []

    for linha in linhas:

        # Linha vazia -> novo bloco
        if linha == "":

            if bloco_atual:

                blocos.append(bloco_atual)

                bloco_atual = []

        else:

            bloco_atual.append(linha)

    # Inclui o último bloco
    if bloco_atual:
        blocos.append(bloco_atual)

    # Cria os dataframes
    dfs = []

    for bloco in blocos:

        texto = "\n".join(bloco)

        df = pd.read_csv(
            StringIO(texto)
        )

        dfs.append(df)

    return {

        "professores": dfs[0],
        "disciplinas": dfs[1],
        "salas": dfs[2],
        "dias": dfs[3],
        "horarios": dfs[4],
        "periodos": dfs[5]
    }

# carrega os dados

dados = carregar_arquivo_unico(
    "cenario_2.csv"
)

df_professores = dados["professores"]
df_disciplinas = dados["disciplinas"]
df_salas = dados["salas"]
df_dias = dados["dias"]
df_horarios = dados["horarios"]
df_periodos = dados["periodos"]

# Definição das constantes

# Carga horária mínima e máxima GLOBAL

G = 2
F = 16

# Conjuntos de dias, horários e salas

DIAS = df_dias["Indice"].tolist()

HORARIOS = df_horarios["Indice"].tolist()

SALAS = df_salas["Indice"].tolist()

# mapeamento dos professores

professores = {}

for _, row in df_professores.iterrows():

    disciplinas_lecionadas = list(

        map(
            int,
            str(row["Leciona"]).split(";")
        )

    )

    professores[row["Indice"]] = {

        "nome": row["Nome"],

        "disciplinas": disciplinas_lecionadas
    }

# mapeamento das disciplinas

disciplinas = {}

for _, row in df_disciplinas.iterrows():

    salas_validas = list(

        map(
            int,
            str(row["Salas"]).split(";")
        )

    )

    disciplinas[row["Indice"]] = {

        "nome": row["Nome"],

        "capacidade": row["Capacidade"],

        "ch": row["CH"],

        "salas": salas_validas
    }

# mapeamento das salas

salas = {}

for _, row in df_salas.iterrows():

    salas[row["Indice"]] = {

        "nome": row["Sala"],

        "capacidade": row["Capacidade"]
    }

# mapeamento dos períodos

periodos = {}

disciplina_periodo = {}

for _, row in df_periodos.iterrows():

    lista_disciplinas = list(

        map(
            int,
            str(row["Disciplinas"]).split(";")
        )

    )

    periodos[row["Periodo"]] = lista_disciplinas

    for d in lista_disciplinas:

        disciplina_periodo[d] = row["Periodo"]

# Mapeamento de professores que lecionam determinada disciplina

disciplina_professores = defaultdict(list)

for pid, pdata in professores.items():

    for d in pdata["disciplinas"]:

        disciplina_professores[d].append(pid)

# Classe aula

class Aula:

    def __init__(
        self,
        disciplina,
        professor,
        sala,
        dia,
        horario
    ):

        self.disciplina = disciplina
        self.professor = professor
        self.sala = sala
        self.dia = dia
        self.horario = horario

    def __repr__(self):

        return (

            f"{disciplinas[self.disciplina]['nome']:20} | "

            f"{professores[self.professor]['nome']:12} | "

            f"Sala {salas[self.sala]['nome']:5} | "

            f"Dia {self.dia} | "

            f"H{self.horario}"

        )

# Classe Tabu S

class TabuSearch:

    def __init__(self, tabu_size=20):

        self.tabu_size = tabu_size

        self.tabu_list = []

        self.best_solution = None

        self.best_cost = float("inf")

    # Gera a solução inicial
    def gerar_solucao_inicial(self):

        solucao = []

        for did, ddata in disciplinas.items():

            professores_validos = disciplina_professores[did]

            # Disciplina sem professor
            if len(professores_validos) == 0:
                continue

            professor = random.choice(
                professores_validos
            )

            salas_validas = ddata["salas"]

            # 60h
            if ddata["ch"] == 60:

                dia1 = random.choice([0, 1, 2])

                dia2 = dia1 + 2

                horario = random.choice(
                    HORARIOS
                )

                sala = random.choice(
                    salas_validas
                )

                aula1 = Aula(
                    did,
                    professor,
                    sala,
                    dia1,
                    horario
                )

                aula2 = Aula(
                    did,
                    professor,
                    sala,
                    dia2,
                    horario
                )

                solucao.append(aula1)

                solucao.append(aula2)

            # 30h
            else:

                dia = random.choice(
                    DIAS
                )

                horario = random.choice(
                    HORARIOS
                )

                sala = random.choice(
                    salas_validas
                )

                aula = Aula(
                    did,
                    professor,
                    sala,
                    dia,
                    horario
                )

                solucao.append(aula)

        return solucao

    # função fitness
    def fitness(self, solucao):

        penalidade = 0

        # professor em apenas uma aula no mesmo horario

        prof_slot = defaultdict(int)

        for aula in solucao:

            chave = (

                aula.professor,

                aula.dia,

                aula.horario
            )

            prof_slot[chave] += 1

        for v in prof_slot.values():

            if v > 1:

                penalidade += 1000 * (v - 1)

        # sala usada apenas uma vez por horario

        sala_slot = defaultdict(int)

        for aula in solucao:

            chave = (

                aula.sala,

                aula.dia,

                aula.horario
            )

            sala_slot[chave] += 1

        for v in sala_slot.values():

            if v > 1:

                penalidade += 1000 * (v - 1)

        # liite de carga horária do professor
        carga_prof = defaultdict(int)

        for aula in solucao:

            carga_prof[aula.professor] += 2

        for pid in professores.keys():

            carga = carga_prof[pid]

            if carga < G:

                penalidade += 500 * (G - carga)

            if carga > F:

                penalidade += 500 * (carga - F)

        # Quantidade de aulas corretas na semana
        qtd_disc = defaultdict(int)

        for aula in solucao:

            qtd_disc[aula.disciplina] += 1

        for did, ddata in disciplinas.items():

            qtd = qtd_disc[did]

            if ddata["ch"] == 60 and qtd != 2:

                penalidade += 5000

            if ddata["ch"] == 30 and qtd != 1:

                penalidade += 5000

        # Aulas em dias consecutivos
        aulas_disc = defaultdict(list)

        for aula in solucao:

            aulas_disc[
                aula.disciplina
            ].append(aula.dia)

        for dias in aulas_disc.values():

            dias = sorted(dias)

            for i in range(len(dias) - 1):

                if abs(dias[i] - dias[i+1]) == 1:

                    penalidade += 300

        # Aulas do mesmo período no mesmo horário
        periodo_slot = defaultdict(int)

        for aula in solucao:

            periodo = disciplina_periodo[
                aula.disciplina
            ]

            chave = (

                periodo,

                aula.dia,

                aula.horario
            )

            periodo_slot[chave] += 1

        for v in periodo_slot.values():

            if v > 1:

                penalidade += 5000 * (v - 1)

        # Professor nao habilitado para lecionar a disciplina
        for aula in solucao:

            if aula.disciplina not in professores[aula.professor]["disciplinas"]:

                penalidade += 10000

        return penalidade

    # Gerar vizinhos
    def gerar_vizinhos(
        self,
        solucao,
        quantidade=30
    ):

        vizinhos = []

        for _ in range(quantidade):

            nova = copy.deepcopy(
                solucao
            )

            aula = random.choice(nova)

            movimento = random.choice([
                "horario",
                "dia",
                "sala"
            ])

            # Movimento horário
            if movimento == "horario":

                novo_horario = random.choice(
                    HORARIOS
                )

                if disciplinas[aula.disciplina]["ch"] == 60:

                    for a in nova:

                        if a.disciplina == aula.disciplina:

                            a.horario = novo_horario

                else:

                    aula.horario = novo_horario

            # Movimento dia
            elif movimento == "dia":

                if disciplinas[aula.disciplina]["ch"] == 60:

                    novo_dia1 = random.choice(
                        [0, 1, 2]
                    )

                    novo_dia2 = novo_dia1 + 2

                    aulas_mesma_disc = [

                        a for a in nova
                        if a.disciplina == aula.disciplina

                    ]

                    aulas_mesma_disc[0].dia = novo_dia1

                    aulas_mesma_disc[1].dia = novo_dia2

                else:

                    aula.dia = random.choice(
                        DIAS
                    )

            # Movimento sala
            elif movimento == "sala":

                salas_validas = disciplinas[
                    aula.disciplina
                ]["salas"]

                nova_sala = random.choice(
                    salas_validas
                )

                if disciplinas[aula.disciplina]["ch"] == 60:

                    for a in nova:

                        if a.disciplina == aula.disciplina:

                            a.sala = nova_sala

                else:

                    aula.sala = nova_sala

            vizinhos.append(nova)

        return vizinhos

    # print
    def assinatura(self, solucao):

        return tuple(sorted(

            (

                a.disciplina,

                a.professor,

                a.sala,

                a.dia,

                a.horario

            )

            for a in solucao
        ))

    # Insere na lista
    def adicionar_tabu(self, solucao):

        assinatura = self.assinatura(
            solucao
        )

        self.tabu_list.append(
            assinatura
        )

        if len(self.tabu_list) > self.tabu_size:

            self.tabu_list.pop(0)

    # Executa
    def executar(self, max_iter=500):

        atual = self.gerar_solucao_inicial()

        atual_custo = self.fitness(
            atual
        )

        self.best_solution = copy.deepcopy(
            atual
        )

        self.best_cost = atual_custo

        for it in range(max_iter):

            vizinhos = self.gerar_vizinhos(
                atual
            )

            melhor_vizinho = None

            melhor_custo = float("inf")

            for viz in vizinhos:

                assinatura = self.assinatura(
                    viz
                )

                custo = self.fitness(
                    viz
                )

                # Critério tabu + aspiração
                if (

                    assinatura not in self.tabu_list

                    or custo < self.best_cost
                ):

                    if custo < melhor_custo:

                        melhor_vizinho = viz

                        melhor_custo = custo

            if melhor_vizinho is None:
                break

            atual = melhor_vizinho

            atual_custo = melhor_custo

            self.adicionar_tabu(
                atual
            )

            # Atualiza melhor solução
            if atual_custo < self.best_cost:

                self.best_solution = copy.deepcopy(
                    atual
                )

                self.best_cost = atual_custo

            print(

                f"Iteração {it+1:3} | "

                f"Custo Atual: {atual_custo:6} | "

                f"Melhor: {self.best_cost:6}"

            )

            # Solução perfeita
            if self.best_cost == 0:

                print(
                    "\nSolução viável encontrada."
                )

                break

        return self.best_solution

# =========================================================
# EXECUÇÃO
# =========================================================

num_execucoes = 10
resultados_custo = []
resultados_tempo = []

melhor_solucao_global = None
melhor_custo_global = float('inf')

print(f"Iniciando {num_execucoes} execuções da Busca Tabu...")

for i in range(num_execucoes):
    
    # 1. Inicia o cronômetro EXATAMENTE antes do algoritmo começar
    start_time = time.time()
    
    # 2. Instancia a busca (para zerar a lista tabu a cada iteração)
    busca = TabuSearch(tabu_size=20)
    solucao_atual = busca.executar(max_iter=500)
    
    # 3. Para o cronômetro EXATAMENTE após a busca terminar
    end_time = time.time()
    
    # 4. Extrai as métricas desta rodada
    tempo_execucao = end_time - start_time
    custo_final = busca.best_cost
    
    resultados_custo.append(custo_final)
    resultados_tempo.append(tempo_execucao)
    
    # 5. Salva a melhor solução de todas as rodadas para gerar a grade final
    if custo_final < melhor_custo_global:
        melhor_custo_global = custo_final
        melhor_solucao_global = solucao_atual
        
    print(f"Rodada {i+1:02d} | Tempo: {tempo_execucao:.4f}s | Custo: {custo_final}")

### =========================================================
### RESULTADO ESTATÍSTICO FINAL
### =========================================================

# Cálculos de Custo
melhor_custo = min(resultados_custo)
pior_custo = max(resultados_custo)
media_custo = sum(resultados_custo) / num_execucoes

# Cálculos de Tempo
melhor_tempo = min(resultados_tempo)
pior_tempo = max(resultados_tempo)
media_tempo = sum(resultados_tempo) / num_execucoes

print("\n=================================================")
print("     RESULTADOS ESTATÍSTICOS (BUSCA TABU)        ")
print("=================================================")
print(f"Total de Execuções: {num_execucoes}")
print(f"CUSTO -> Melhor: {melhor_custo} | Médio: {media_custo:.2f} | Pior: {pior_custo}")
print(f"TEMPO -> Melhor: {melhor_tempo:.4f}s | Médio: {media_tempo:.4f}s | Pior: {pior_tempo:.4f}s")
print("=================================================\n")