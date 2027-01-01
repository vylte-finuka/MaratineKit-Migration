# Correction du simulateur Shixbook To1 (Slura 01012719)

`corriger_simulateur.py` corrige une copie de `ygf1-sim.exe` et laisse l'original intact.

```powershell
python corriger_simulateur.py ygf1-sim.exe ygf1-sim-corrige.exe
```

Il faut Python 3.9 ou plus récent. Le script vérifie l'empreinte SHA-256 et refuse tout autre fichier que le simulateur du build 01012719.

## Ce qui est corrigé

**Démarrage bloqué sur un écran violet (`[S]`)**
Le firmware `ygf1-fw` refuse un noyau de plus de 4 Mio en mémoire, et celui du build 01012719 fait 4 218 880 octets. La limite passe à `0x4E0000`, et la table système UEFI, placée juste après, va de `0x80400000` à `0x804E0000`.

**Photo à la place de Slura en posture Montre**
Replié, le simulateur dessinait son propre cadran. Il affiche maintenant l'écran de Slura.

## Dans les sources

Ce script est une solution d'attente : ces deux corrections sont à reporter dans `ygf1-fw` et `ygf1-sim`. Le tampon de lecture du disque est à `0x80500000` ; il faudra le déplacer avant que le noyau atteigne 5 Mio.
