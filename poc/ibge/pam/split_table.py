import pandas as pd
import re
from pathlib import Path

def slugify(txt: str) -> str:
    txt = re.sub(r'^\s*Variável\s*-\s*', '', str(txt), flags=re.IGNORECASE)
    txt = txt.strip()
    txt = re.sub(r'[\\/*?:"<>|#%{}$!@+=`~^;,\s]+', '_', txt)
    txt = re.sub(r'_+', '_', txt).strip('_')
    return txt or "subtabela"

def split_csv(csv_path: str, out_dir: str = "subtabelas_csv"):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)

    # >>> ALTERAÇÃO AQUI: força muitas colunas para tolerar linhas com 1 coluna e outras com várias
    max_cols = 256  # pode ajustar se precisar
    df = pd.read_csv(
        csv_path,
        sep=';',
        quotechar='"',
        header=None,
        names=[f"c{i}" for i in range(max_cols)],
        dtype=str,
        keep_default_na=False,
        encoding='utf-8-sig',
        engine='python'
    )

    col0 = df.iloc[:, 0].fillna("").astype(str)

    starts = col0[col0.str.match(r'^\s*Variável\s*-', case=False, na=False)].index.tolist()
    if not starts:
        raise ValueError("Nenhuma linha de subtabela encontrada (padrão 'Variável -').")

    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else len(df)

        fname_base = slugify(df.iat[s, 0])

        # última linha consecutiva 'Município' após 'Variável -'
        header_idx = None
        j = s + 1
        while j < e and str(df.iat[j, 0]).strip().lower() == "município":
            header_idx = j
            j += 1
        if header_idx is None:
            header_idx = min(s + 1, e - 1)

        header = df.iloc[header_idx].tolist()

        data_start, data_end = header_idx + 1, e

        # corta 'Fonte:' se aparecer
        bloco_col0 = df.iloc[data_start:data_end, 0].fillna("").astype(str)
        fonte_pos = bloco_col0[bloco_col0.str.startswith("Fonte:", na=False)].index.tolist()
        if fonte_pos:
            data_end = min(fonte_pos)

        sub = df.iloc[data_start:data_end].copy()

        # remove linhas totalmente vazias
        sub = sub[~sub.apply(lambda r: all((str(x).strip() == "" for x in r)), axis=1)]
        if sub.empty:
            continue

        # ajusta largura do cabeçalho
        # remove colunas “sobrando” que são todas vazias (por causa do names=[...])
        # encontra a última coluna não-vazia em pelo menos uma linha de dados
        last_real_col = sub.columns[(sub.apply(lambda c: c.astype(str).str.strip().ne("").any()))].max()
        if last_real_col is not None:
            # mantém até a última coluna realmente usada
            used_cols = list(sub.columns[: (int(str(last_real_col)[1:]) + 1) ])  # c0..cN
            sub = sub[used_cols]
            header = header[:len(used_cols)]

        if len(header) < sub.shape[1]:
            header = header + [f"col_{k}" for k in range(len(header)+1, sub.shape[1]+1)]
        elif len(header) > sub.shape[1]:
            header = header[:sub.shape[1]]
        sub.columns = header

        # normaliza '-' e '...'
        sub = sub.replace({"-": "Zero absoluto", "..": "Valor nao se aplica", "...": "Valor nao disponivel"})

        # salva
        fname, k = fname_base, 1
        while (out / f"{fname}.csv").exists():
            k += 1; fname = f"{fname_base}__{k}"
        sub.to_csv(out / f"{fname}.csv", index=False, encoding="utf-8-sig")
        print(f"Exportado: {fname}.csv  (linhas: {len(sub)})")

if __name__ == "__main__":
    year = 2023
    split_csv(f"dataset/{year}.csv", out_dir=f"pam/{year}")
