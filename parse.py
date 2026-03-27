#!/usr/bin/env python3
import sys
import math
from collections import defaultdict

# =========================
# STATE
# =========================
class State:
    def __init__(self, lhs, rhs, dot, start, weight, children):
        self.lhs = lhs
        self.rhs = rhs
        self.dot = dot
        self.start = start
        self.weight = weight
        self.children = children

    def key(self):
        return (self.lhs, tuple(self.rhs), self.dot, self.start)

    def is_complete(self):
        return self.dot == len(self.rhs)

    def next_symbol(self):
        if self.dot < len(self.rhs):
            return self.rhs[self.dot]
        return None


# =========================
# READ GRAMMAR
# =========================
def read_grammar(file):
    grammar = defaultdict(list)
    nonterminals = set()

    with open(file) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            parts = line.split()
            if len(parts) < 3:
                continue

            try:
                prob = float(parts[0])
            except:
                continue

            lhs = parts[1]
            rhs = parts[2:]

            weight = -math.log2(prob)

            grammar[lhs].append((rhs, weight))
            nonterminals.add(lhs)

    return grammar, nonterminals


# =========================
# EARLEY PARSER
# =========================
def earley_parse(words, grammar, nonterminals):
    n = len(words)

    chart = [dict() for _ in range(n + 1)]
    agenda = [[] for _ in range(n + 1)]

    def add_state(j, state):
        key = state.key()
        if key not in chart[j] or state.weight < chart[j][key].weight:
            chart[j][key] = state
            agenda[j].append(state)
            return True
        return False

    # =========================
    # MULTIPLE START SYMBOLS (FIX)
    # =========================
    start_symbols = []
    if "ROOT" in grammar:
        start_symbols.append("ROOT")
    if "TOP" in grammar:
        start_symbols.append("TOP")
    if "S" in grammar:
        start_symbols.append("S")

    # initialize
    for start_symbol in start_symbols:
        for rhs, w in grammar[start_symbol]:
            add_state(0, State(start_symbol, rhs, 0, 0, w, []))

    # =========================
    # MAIN LOOP
    # =========================
    for j in range(n + 1):
        i = 0
        while i < len(agenda[j]):
            state = agenda[j][i]
            i += 1

            if state.is_complete():
                # COMPLETE
                for prev in chart[state.start].values():
                    if prev.next_symbol() == state.lhs:
                        new_state = State(
                            prev.lhs,
                            prev.rhs,
                            prev.dot + 1,
                            prev.start,
                            prev.weight + state.weight,
                            prev.children + [(state.lhs, state.children, state.start, j)]
                        )
                        add_state(j, new_state)

            else:
                next_sym = state.next_symbol()

                # PREDICT
                if next_sym in nonterminals:
                    for rhs, w in grammar[next_sym]:

                        # LEXICAL RULE (POS → word)
                        if len(rhs) == 1 and j < n and rhs[0] == words[j]:
                            lex_state = State(
                                next_sym,
                                rhs,
                                1,
                                j,
                                w,
                                [(words[j], [], j, j + 1)]
                            )
                            add_state(j + 1, lex_state)

                        else:
                            add_state(j, State(next_sym, rhs, 0, j, w, []))

                else:
                    # SCAN (direct terminals)
                    if j < n and next_sym == words[j]:
                        new_state = State(
                            state.lhs,
                            state.rhs,
                            state.dot + 1,
                            state.start,
                            state.weight,
                            state.children + [(words[j], [], j, j + 1)]
                        )
                        add_state(j + 1, new_state)

    # =========================
    # FINAL ACCEPTANCE
    # =========================
    best = None
    for state in chart[n].values():
        if state.lhs in start_symbols and state.is_complete() and state.start == 0:
            if best is None or state.weight < best.weight:
                best = state

    return best, start_symbols


# =========================
# TREE FORMAT
# =========================
def format_tree(node):
    label, children, _, _ = node

    if not children:
        return label

    s = f"({label}"
    for child in children:
        s += " " + format_tree(child)
    s += ")"
    return s


# =========================
# MAIN
# =========================
def main():
    if len(sys.argv) != 3:
        print("Usage: ./parse.py foo.gr foo.sen")
        return

    grammar, nonterminals = read_grammar(sys.argv[1])

    with open(sys.argv[2]) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            words = line.split()

            result, start_symbols = earley_parse(words, grammar, nonterminals)

            if result is None:
                print("NONE")
                
                continue

            root = (result.lhs, result.children, 0, len(words))

            print(format_tree(root))
            print(result.weight)


if __name__ == "__main__":
    main()