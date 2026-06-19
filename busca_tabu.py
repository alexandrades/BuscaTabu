import random
import math
import copy
from typing import List, Tuple


# ===========================================================
#                       MOVE STRUCT
# ===========================================================
class Move:
    def __init__(self, index: int, old_value: int, new_value: int):
        self.index = index
        self.old_value = old_value
        self.new_value = new_value


# ===========================================================
#                       SOLUTION CLASS
# ===========================================================
class Solution:
    def __init__(self, n_vars: int):
        # Representação genérica da solução
        self.x: List[int] = [0] * n_vars
        self.cost: float = math.inf

    # -------- AVALIA A SOLUÇÃO (mude isso!) ----------------
    def evaluate(self) -> float:
        """
        Avalie sua solução aqui.
        Para alocação de horários, você colocaria penalidades de conflitos, etc.
        """
        # Exemplo simplificado: custo = soma dos valores
        self.cost = sum(self.x)
        return self.cost

    # -------- GERA VIZINHANÇA (mude isso!) -----------------
    def neighborhood(self) -> List[Move]:
        """
        Retorna uma lista de movimentos possíveis a partir da solução atual.
        Aqui usamos um simple flip binário (0→1 / 1→0).
        """
        neighbors = []
        for i in range(len(self.x)):
            m = Move(i, self.x[i], 1 - self.x[i])  # flip
            neighbors.append(m)
        return neighbors

    # -------- APLICA MOVE ----------------------------------
    def apply(self, m: Move):
        self.x[m.index] = m.new_value

    # -------- DESFAZ MOVE ----------------------------------
    def undo(self, m: Move):
        self.x[m.index] = m.old_value

    # -------- CÓPIA PROFUNDA --------------------------------
    def clone(self):
        s = Solution(len(self.x))
        s.x = self.x.copy()
        s.cost = self.cost
        return s


# ===========================================================
#                       TABU SEARCH
# ===========================================================
class TabuSearch:
    def __init__(self, tabu_tenure=7, max_iter=200):
        self.tabu_tenure = tabu_tenure
        self.max_iter = max_iter
        self.tabu_list = {}  # variável → tempo tabu restante

    # -------------------------------------------------------
    def run(self, initial_solution: Solution) -> Solution:

        current = initial_solution.clone()
        current.evaluate()

        best_global = current.clone()

        for it in range(self.max_iter):

            best_neighbor_cost = math.inf
            best_move = None
            best_move_tabu = False

            # Gera vizinhança
            for move in current.neighborhood():
                is_tabu = move.index in self.tabu_list

                # Testa movimento
                current.apply(move)
                c = current.evaluate()

                # Critério de aspiração
                aspiration = c < best_global.cost

                if (not is_tabu or aspiration) and c < best_neighbor_cost:
                    best_neighbor_cost = c
                    best_move = move
                    best_move_tabu = is_tabu

                current.undo(move)

            # Aplica melhor movimento encontrado
            current.apply(best_move)
            current.evaluate()

            # Atualiza tabu list
            self.update_tabu()
            self.tabu_list[best_move.index] = self.tabu_tenure

            # Atualiza melhor global
            if current.cost < best_global.cost:
                best_global = current.clone()

            # LOG opcional:
            print(f"Iter {it:3d} | Current = {current.cost:.2f} | Best = {best_global.cost:.2f}")

        return best_global

    # -------------------------------------------------------
    def update_tabu(self):
        """
        Reduz o tempo tabu de cada item; remove os expirados.
        """
        remove_keys = []
        for k in self.tabu_list:
            self.tabu_list[k] -= 1
            if self.tabu_list[k] <= 0:
                remove_keys.append(k)
        for k in remove_keys:
            del self.tabu_list[k]
