"""Cycle-exact executable interface specification; not synthesizable RTL."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Op:
    name:str
    a:int=0
    b:int=0
    c:int=0

class Core:
    def __init__(self, program):
        if not 1 <= len(program) <= 255: raise ValueError("program length")
        self.program=tuple(program)
        self.reset()

    def reset(self):
        self.tick=0
        self.pc=0
        self.out=0
        self.oe=0
        self.last=0
        self.remaining=None
        self.err=None
        self.halted=False
        self.capture=[]

    def _fault(self, why):
        self.err=why
        self.out=self.oe=0
        self.halted=True
        self.remaining=None

    def step(self, pins):
        """Observe an already synchronized input octet once per rising clock."""
        if not isinstance(pins,int) or not 0<=pins<=255: raise ValueError("pins")
        self.tick+=1
        if self.halted:return
        if not 0<=self.pc<len(self.program):
            self._fault("pc");return
        op=self.program[self.pc]
        n,a,b,c=op.name,op.a,op.b,op.c
        if n=="drive":
            self.out=(self.out&~a)|(b&a); self.oe=(self.oe&~a)|(c&a)
            self.pc+=1
        elif n=="wait":
            if self.remaining is None:self.remaining=a
            self.remaining-=1
            if self.remaining==0:self.remaining=None;self.pc+=1
        elif n=="sample":
            self.last=pins&a; self.capture.append((self.tick,self.last)); self.pc+=1
        elif n=="await":
            # Match has priority at the exact final sample.
            if (pins&a)==b:self.pc+=1;self.remaining=None
            else:
                if self.remaining is None:self.remaining=c
                self.remaining-=1
                if self.remaining==0:
                    self._fault("timeout")
        elif n=="jump_if":
            self.pc=c if (self.last&a)==b else self.pc+1
        elif n=="halt":
            self.halted=True
        else:raise ValueError(n)

def assemble(text):
    rules={"drive":((0,255),(0,255),(0,255)), "wait":((1,65535),),
           "sample":((0,255),),"await":((1,255),(0,255),(1,65535)),
           "jump_if":((0,255),(0,255),(0,254)), "halt":()}
    program=[]
    for line in text.splitlines():
        parts=line.split("#",1)[0].split()
        if not parts:continue
        name,*values=parts
        if name not in rules or len(values)!=len(rules[name]):raise ValueError(line)
        numbers=[int(v,0) for v in values]
        if any(not lo<=v<=hi for v,(lo,hi) in zip(numbers,rules[name])):raise ValueError(line)
        if name in ("await","jump_if") and numbers[1]&~numbers[0]:raise ValueError("unreachable mask")
        program.append(Op(name,*numbers))
    if not 1<=len(program)<=255:raise ValueError("program length")
    if any(x.name=="jump_if" and x.c>=len(program) for x in program):raise ValueError("jump target")
    return tuple(program)

def uart_tx(byte, ticks_per_bit=16):
    if not 0<=byte<=255 or not 2<=ticks_per_bit<=65536:raise ValueError("frame parameters")
    bits=[0,*[(byte>>n)&1 for n in range(8)],1]
    return assemble("\n".join([*(f"drive 1 {x} 1\nwait {ticks_per_bit-1}" for x in bits),"halt"]))

def i2c_start():
    # Push-pull on neither line: a high bus value always means release.
    # Bits 0 and 1 are modeled with independent external pull-ups.
    return assemble("drive 3 0 0\nawait 3 3 12\ndrive 1 0 1\nwait 4\ndrive 2 0 2\nhalt")
