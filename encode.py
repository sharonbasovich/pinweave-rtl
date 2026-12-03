"""Stable encoder and exact I/O oracle vectors for the staged RTL."""
from pathlib import Path
from pinweave import Core,assemble,uart_tx,i2c_start
OPCODES={"drive":1,"wait":2,"sample":3,"await":4,"jump_if":5,"halt":6}
FAULT={None:0,"pc":1,"timeout":2}
def encode(op):
    n,a,b,c=op.name,op.a,op.b,op.c
    k=OPCODES[n]<<40
    if n in ("drive","await","jump_if"):k|=(a<<32)|(b<<24)
    if n=="drive":k|=c<<16
    if n in ("await","jump_if"):k|=c
    if n=="sample":k|=a<<32
    if n=="wait":k|=a
    return k
def vectors():
    cases=[(uart_tx(x,9),[0]*93) for x in (0,0x55,0xA5,255)]
    cases.extend((assemble(f"drive 1 1 1\nawait 2 2 {limit}\nsample 15\nhalt"),
                  [0]+[2 if i==at else 0 for i in range(1,limit+1)]+[1,0,0])
                 for limit in (1,2,17) for at in (0,limit))
    cases.extend([(i2c_start(),[0]*7+[3]*9),
        (assemble("sample 16\njump_if 16 16 3\nhalt\ndrive 4 4 4\nhalt"),[16,0,0,0,0,0]),
        (assemble("drive 8 8 8"),[0,0,0])])
    for prog,inputs in cases:
        core=Core(prog)
        yield "CASE "+str(len(prog))
        for inst in prog:yield format(encode(inst),"011x")
        yield "STEPS "+str(len(inputs))
        for value in inputs:
            size=len(core.capture)
            core.step(value)
            yield " ".join(f"{d:x}" for d in (value,core.pc,core.out,core.oe,core.last,
                        int(len(core.capture)>size),int(core.halted),FAULT[core.err]))
if __name__=="__main__":
    Path("oracle.vec").write_text("\n".join(vectors())+"\n")
