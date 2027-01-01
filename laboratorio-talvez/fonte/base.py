BASE='''import random
import numpy as np
from math import sin, cos, asin, pi, sqrt, exp, ceil, gcd, radians, degrees, isclose
from contextlib import redirect_stdout
from io import StringIO
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import UnitaryGate
from qiskit.quantum_info import (Statevector, DensityMatrix, Operator, SparsePauliOp,
                                 StabilizerState, partial_trace)
from gjq_client import LocalSimulator, Sampler

simulador = LocalSimulator()                 # simulador do GJQ: sem chave e sem custo

def medir(circuito, vezes=1000, semente=7):
    """Roda o circuito e conta os resultados."""
    c = circuito.copy(); c.measure_all()
    with redirect_stdout(StringIO()):        # esconde os avisos técnicos do SDK
        r = Sampler(backend=simulador, options={"seed": semente}).run(c, shots=vezes).result()
    return {k: int(v) for k, v in sorted(r["counts"].items()) if v}

def chance(circuito, vezes=4000):
    """Fração das vezes em que o qubit 0 deu 1."""
    return sum(v for k, v in medir(circuito, vezes).items() if k[-1] == "1")/vezes

def confere(frase, deu_certo):
    print("OK    " if deu_certo else "REVER ", frase)
    assert deu_certo, frase

random.seed(7)'''
