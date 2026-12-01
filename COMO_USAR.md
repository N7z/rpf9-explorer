# juntar_pecas.py

Junta várias peças exportadas em OBJ (cabeça, mãos, pés, roupa) num único modelo.

## Passo a passo

1. No rpf9-explorer, abra cada peça e clique em **Export OBJ...**.
   Salve todas na mesma pasta, por exemplo `D:\GTA6_Assets\vicki_pecas\`.
   - Exporte a versão mais detalhada (a de maior tamanho entre as variantes com o mesmo nome).
2. Rode:

   ```powershell
   python juntar_pecas.py D:\GTA6_Assets\vicki_pecas -o D:\GTA6_Assets\vicki_completa
   ```

   Ou escolha arquivo por arquivo:

   ```powershell
   python juntar_pecas.py cabeca.obj hand_fr1.obj feet_fr1.obj camisa.obj -o vicki_completa
   ```

3. Abra `vicki_completa\vicki_completa.obj` no Blender (File > Import > Wavefront OBJ).

## Se uma peça ficar fora do lugar

O script mostra a "caixa" (x/y/z mínimo e máximo) de cada peça. Se uma peça estiver deslocada,
corrija com `@x,y,z`:

```powershell
python juntar_pecas.py cabeca.obj "camisa.obj@0,0.05,0" -o teste
```

## O que ele faz

- Junta os vértices e corrige os índices das faces.
- Renomeia os materiais com o nome da peça, para que dois "skin" diferentes não se misturem.
- Copia as texturas para `textures/<peça>/`.
- Cada peça vira um objeto separado no Blender.

## O que ele não faz

- Não aplica esqueleto, pose, animação nem expressões faciais. O rpf9-explorer não exporta esses dados.
- Não cria texturas que o explorer não exportou. Uma peça cinza no explorer continua cinza aqui.
- Não esconde a pele que fica por baixo da roupa. No jogo isso é feito por máscaras, então pode
  aparecer pele atravessando a roupa. Dá para apagar esses pedaços no Blender.
