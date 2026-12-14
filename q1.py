import numpy as np, pandas as pd, explore as ex
days=ex.load(); nd=len(days); cuts=np.array_split(np.arange(nd),4)
for n,c in enumerate(cuts):
    D=[days[i] for i in c]
    prng=np.mean([d["prior"]["high"]-d["prior"]["low"] for d in D]); orng=np.mean([d["on"]["high"]-d["on"]["low"] for d in D])
    b=pd.concat([d["win"].iloc[d["j0"]:d["j0"]+18] for d in D]); vol=b.volume.mean(); rng=(b.high-b.low).mean(); dl=b.delta.abs().mean()
    px=np.mean([d["win"].iloc[d["j0"]].open for d in D]); ret=np.mean([(d["win"].iloc[d["j0"]+17].close-d["win"].iloc[d["j0"]].open) for d in D])
    print(f"Q{n+1} {D[0]['date']}..{D[-1]['date']} prior rng {prng:.0f} on rng {orng:.0f} 5m rng {rng:.1f} vol {vol:.0f} |delta| {dl:.0f} px {px:.0f} avg 90m drift {ret:.1f}")
