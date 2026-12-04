from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]
TEXT = {
    "en": {
        "title": "Armenia e-gov interactive budget: DuckDB examples",
        "intro": "This notebook uses the local trilingual DuckDB snapshot from [e-gov.am](https://www.e-gov.am/interactive-budget/). Monetary values are unscaled and interpreted as AMD; charts divide by 1 billion for readability. The 2020 and 2026 snapshots are not complete-year execution.",
        "setup": "Open the database read-only. If only the compressed snapshot exists, restore it into a temporary project directory, verify its SHA-256 and remove that copy in the final cell.",
        "sources": "## 1. Source coverage\n\nSix XML datasets are expected per year. Missing files remain visible in the manifest and are not replaced with estimates.",
        "annual": "## 2. Annual adjusted plan and execution\n\nThe adjusted plan is `PLAN + CHANGE`. Compare dates in `snapshot_date` before interpreting year-to-year changes.",
        "plan": "Adjusted plan", "executed": "Executed", "annual_title": "Adjusted plan and execution by budget year", "amount_bn": "Billion source monetary units",
        "groups": "## 3. Functional groups in 2024\n\nTop-level labels use zero-filled lower classification codes. The selected language is used with Armenian as a fallback.",
        "groups_title": "Largest functional groups in 2024",
        "ministries": "## 4. Institutions in 2024\n\nExecution percentage is derived from detailed published values, not supplied by the source.",
        "ministries_title": "Largest institutions by adjusted plan in 2024", "execution": "Execution, %",
        "labels": "## 5. Trilingual label search\n\nSearch Armenian, English and Russian versions of the same classification labels. Change the terms to explore another topic.",
        "details": "## 6. Detailed allocations\n\nEach row retains ministry, expense item, classification, source file and row lineage.",
        "contracts": "## 7. Procurement contracts\n\nBeneficiary names are official Armenian proper names and are intentionally not machine-translated.",
        "contracts_title": "Largest beneficiaries by paid value in 2024", "paid_bn": "Paid, billion source units",
        "attachments": "## 8. Attachment catalogue\n\nA URL is not a downloaded document. `not_requested` is the initial state; only `downloaded` with a local path and checksum confirms retrieval.",
        "lineage": "## 9. Trace a value to its source\n\nThe typed allocation joins to generic XML attributes and the original URL/SHA-256. Original XML bytes are recoverable from the compressed `.XML.zst` files in `data/raw/xml/`.",
        "quality": "## 10. Quality checks\n\nWarnings describe source gaps or incomplete optional processing; they are not silently repaired.",
        "close": "The read-only connection is closed and any temporary decompressed database is removed.",
    },
    "hy": {
        "title": "Հայաստանի e-gov ինտերակտիվ բյուջե․ DuckDB օրինակներ",
        "intro": "Այս նոթբուքը օգտագործում է [e-gov.am](https://www.e-gov.am/interactive-budget/) կայքի տեղական եռալեզու DuckDB պատճենը։ Դրամական արժեքները չեն մասշտաբավորվում և մեկնաբանվում են որպես AMD․ գրաֆիկներում դրանք բաժանված են 1 միլիարդի։ 2020 և 2026 թվականների պատճենները կատարողականի ամբողջական տարեկան արդյունքներ չեն։",
        "setup": "Բացեք բազան միայն կարդալու ռեժիմով։ Եթե առկա է միայն սեղմված պատճենը, վերականգնեք այն ժամանակավոր նախագծային կատալոգում, ստուգեք SHA-256-ը և վերջին բջիջում ջնջեք այդ պատճենը։",
        "sources": "## 1. Աղբյուրների ծածկույթ\n\nՅուրաքանչյուր տարի ակնկալվում է վեց XML տվյալների խումբ։ Բացակայող ֆայլերը մնում են տեսանելի գրանցամատյանում և չեն փոխարինվում գնահատականներով։",
        "annual": "## 2. Տարեկան ճշգրտված պլան և կատարողական\n\nՃշգրտված պլանը `PLAN + CHANGE` է։ Տարիների փոփոխությունները մեկնաբանելուց առաջ համեմատեք `snapshot_date` արժեքները։",
        "plan": "Ճշգրտված պլան", "executed": "Կատարված", "annual_title": "Ճշգրտված պլան և կատարողական ըստ բյուջետային տարվա", "amount_bn": "Միլիարդ սկզբնական դրամական միավոր",
        "groups": "## 3. 2024 թվականի գործառնական խմբեր\n\nԲարձր մակարդակի անվանումներում ստորին դասակարգման ծածկագրերը զրոներ են։ Օգտագործվում է ընտրված լեզուն՝ հայերեն որպես պահուստային տարբերակ։",
        "groups_title": "2024 թվականի խոշորագույն գործառնական խմբեր",
        "ministries": "## 4. 2024 թվականի հաստատություններ\n\nԿատարողականի տոկոսը հաշվարկվում է հրապարակված մանրամասն արժեքներից և աղբյուրի դաշտ չէ։",
        "ministries_title": "2024 թվականի խոշորագույն հաստատություններ ըստ ճշգրտված պլանի", "execution": "Կատարողական, %",
        "labels": "## 5. Եռալեզու անվանումների որոնում\n\nՓնտրեք նույն դասակարգման անվանումների հայերեն, անգլերեն և ռուսերեն տարբերակները։ Փոխեք բառերը՝ այլ թեմա ուսումնասիրելու համար։",
        "details": "## 6. Մանրամասն բյուջետային տողեր\n\nՅուրաքանչյուր տող պահպանում է նախարարությունը, ծախսային հոդվածը, դասակարգումը, աղբյուրի ֆայլը և տողի ծագումը։",
        "contracts": "## 7. Գնումների պայմանագրեր\n\nՇահառուների անվանումները պաշտոնական հայերեն սեփական անուններ են և միտումնավոր մեքենայական չեն թարգմանվում։",
        "contracts_title": "2024 թվականի խոշորագույն շահառուներ ըստ վճարված գումարի", "paid_bn": "Վճարված, միլիարդ սկզբնական միավոր",
        "attachments": "## 8. Հավելվածների գրանցամատյան\n\nURL-ը ներբեռնված փաստաթուղթ չէ։ `not_requested`-ը սկզբնական վիճակ է․ միայն `downloaded`-ը՝ տեղական ուղիով և SHA-256-ով, հաստատում է ներբեռնումը։",
        "lineage": "## 9. Արժեքի ծագման հետագծում\n\nՏիպավորված բյուջետային տողը միացվում է XML ատրիբուտներին և սկզբնական URL/SHA-256-ին։ XML-ի սկզբնական բայթերը կարելի է վերականգնել `data/raw/xml/`-ի սեղմված `.XML.zst` ֆայլերից։",
        "quality": "## 10. Որակի ստուգումներ\n\nԶգուշացումները նկարագրում են աղբյուրի բացակայություններ կամ կամավոր գործընթացի թերիություն և լռելյայն չեն ուղղվում։",
        "close": "Միայն կարդալու միացումը փակվում է, իսկ ժամանակավոր վերականգնված բազայի պատճենը ջնջվում է։",
    },
    "ru": {
        "title": "Интерактивный бюджет Армении e-gov: примеры DuckDB",
        "intro": "Тетрадь использует локальный трёхъязычный снимок DuckDB сайта [e-gov.am](https://www.e-gov.am/interactive-budget/). Денежные значения не масштабируются и интерпретируются как AMD; для графиков они делятся на 1 миллиард. Снимки 2020 и 2026 не являются полными годовыми итогами исполнения.",
        "setup": "Открываем базу только для чтения. Если есть только сжатый снимок, восстанавливаем его во временный каталог проекта, проверяем SHA-256 и удаляем копию в последней ячейке.",
        "sources": "## 1. Покрытие источников\n\nДля каждого года ожидается шесть XML-наборов. Отсутствующие файлы остаются видимыми в манифесте и не заменяются оценками.",
        "annual": "## 2. Годовой скорректированный план и исполнение\n\nСкорректированный план равен `PLAN + CHANGE`. Перед интерпретацией изменений между годами сравните `snapshot_date`.",
        "plan": "Скорректированный план", "executed": "Исполнено", "annual_title": "План и исполнение по бюджетным годам", "amount_bn": "Млрд исходных денежных единиц",
        "groups": "## 3. Функциональные группы в 2024 году\n\nУ названий верхнего уровня нижние коды классификации заполнены нулями. Используется выбранный язык с армянским как запасным.",
        "groups_title": "Крупнейшие функциональные группы 2024 года",
        "ministries": "## 4. Ведомства в 2024 году\n\nПроцент исполнения рассчитан из опубликованных детальных значений, а не взят из источника.",
        "ministries_title": "Крупнейшие ведомства по скорректированному плану в 2024", "execution": "Исполнение, %",
        "labels": "## 5. Трёхъязычный поиск названий\n\nИщем армянские, английские и русские версии одних и тех же названий классификации. Измените слова для исследования другой темы.",
        "details": "## 6. Детальные бюджетные строки\n\nКаждая строка сохраняет ведомство, статью расходов, классификацию, исходный файл и происхождение строки.",
        "contracts": "## 7. Договоры закупок\n\nНазвания контрагентов — официальные армянские имена собственные и намеренно не переводятся машинно.",
        "contracts_title": "Крупнейшие контрагенты по оплате в 2024 году", "paid_bn": "Оплачено, млрд исходных единиц",
        "attachments": "## 8. Каталог вложений\n\nURL не означает скачанный документ. `not_requested` — исходное состояние; только `downloaded` с локальным путём и SHA-256 подтверждает получение файла.",
        "lineage": "## 9. Прослеживание значения до источника\n\nТипизированная строка соединяется с XML-атрибутами и исходными URL/SHA-256. Исходные байты XML восстанавливаются из сжатых `.XML.zst` файлов в `data/raw/xml/`.",
        "quality": "## 10. Проверки качества\n\nПредупреждения описывают пропуски источника или незавершённую необязательную обработку и не исправляются скрытно.",
        "close": "Соединение закрывается, а временная распакованная копия базы удаляется.",
    },
}


def md(value):
    return nbformat.v4.new_markdown_cell(value)


def code(value):
    return nbformat.v4.new_code_cell(value)


def generate(lang: str) -> None:
    text = TEXT[lang]
    name = f"group_name_{lang}"
    ministry = f"ministry_name_{lang}"
    item = f"item_name_{lang}"
    cells = [
        md(f"# {text['title']}\n\n{text['intro']}"),
        md(text["setup"]),
        code("""from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import tempfile
import duckdb
import matplotlib.pyplot as plt
import pandas as pd

DB_PATH = Path('../../data/arm_egov_budget.duckdb').resolve()
COMPRESSED_DB_PATH = Path('../../data/arm_egov_budget.duckdb.zst').resolve()
_workdir = None
if not DB_PATH.exists():
    _workdir = Path(tempfile.mkdtemp(prefix='.notebook-', dir=DB_PATH.parent))
    DB_PATH = _workdir / 'arm_egov_budget.duckdb'
    with DB_PATH.open('wb') as stream:
        subprocess.run(['zstd', '-d', '-q', '--stdout', str(COMPRESSED_DB_PATH)], stdout=stream, check=True)
    expected = json.loads(Path('../../data/parquet/manifest.json').read_text(encoding='utf-8'))['source_database']
    digest = hashlib.sha256()
    with DB_PATH.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    assert digest.hexdigest() == expected['sha256'], 'Restored database checksum mismatch'
    assert DB_PATH.stat().st_size == expected['size_bytes'], 'Restored database size mismatch'
con = duckdb.connect(str(DB_PATH), read_only=True)
plt.rcParams['figure.figsize'] = (11, 5)
plt.rcParams['axes.titlesize'] = 14
print('Database: verified compressed snapshot' if _workdir else 'Database: working DuckDB')"""),
        md(text["sources"]),
        code("""sources = con.execute('''
    SELECT budget_year, dataset, http_status, parsed_rows, parse_status, url
    FROM meta_file
    ORDER BY budget_year, dataset
''').df()
sources.groupby(['budget_year', 'http_status'], as_index=False).agg(files=('dataset', 'count'), rows=('parsed_rows', 'sum'))"""),
        md(text["annual"]),
        code(f"""annual = con.execute('''
    SELECT budget_year,
           sum(adjusted_plan_value)::DOUBLE / 1e9 AS adjusted_plan_bn,
           sum(amount_value)::DOUBLE / 1e9 AS amount_bn,
           round(100 * sum(amount_value) / nullif(sum(adjusted_plan_value), 0), 2)::DOUBLE AS execution_pct,
           min(snapshot_date) AS snapshot_date
    FROM v_budget_allocation
    GROUP BY budget_year
    ORDER BY budget_year
''').df()
display(annual)
x = range(len(annual))
fig, ax = plt.subplots()
ax.bar([value - 0.2 for value in x], annual['adjusted_plan_bn'].astype(float), width=0.4, label={text['plan']!r})
ax.bar([value + 0.2 for value in x], annual['amount_bn'].astype(float), width=0.4, label={text['executed']!r})
ax.set_xticks(list(x), annual['budget_year'])
ax.set_ylabel({text['amount_bn']!r})
ax.set_title({text['annual_title']!r})
ax.legend()
fig.tight_layout()
plt.show()"""),
        md(text["groups"]),
        code(f"""groups = con.execute('''
    SELECT group_code, coalesce({name}, group_name_hy, group_code) AS name,
           adjusted_plan_value::DOUBLE / 1e9 AS adjusted_plan_bn,
           amount_value::DOUBLE / 1e9 AS amount_bn, execution_pct
    FROM v_budget_by_group
    WHERE budget_year = 2024
    ORDER BY adjusted_plan_value DESC
    LIMIT 12
''').df()
display(groups)
plot_data = groups.iloc[::-1]
fig, ax = plt.subplots(figsize=(11, 7))
ax.barh(plot_data['name'], plot_data['adjusted_plan_bn'].astype(float), label={text['plan']!r})
ax.barh(plot_data['name'], plot_data['amount_bn'].astype(float), label={text['executed']!r})
ax.set_xlabel({text['amount_bn']!r})
ax.set_title({text['groups_title']!r})
ax.legend()
fig.tight_layout()
plt.show()"""),
        md(text["ministries"]),
        code(f"""ministries = con.execute('''
    SELECT ministry_code, coalesce({ministry}, ministry_name_hy, ministry_code) AS name,
           adjusted_plan_value::DOUBLE / 1e9 AS adjusted_plan_bn,
           amount_value::DOUBLE / 1e9 AS amount_bn, execution_pct
    FROM v_budget_by_ministry
    WHERE budget_year = 2024
    ORDER BY adjusted_plan_value DESC
    LIMIT 15
''').df()
display(ministries)
plot_data = ministries.iloc[::-1]
fig, ax = plt.subplots(figsize=(11, 8))
ax.barh(plot_data['name'], plot_data['execution_pct'].astype(float))
ax.set_xlabel({text['execution']!r})
ax.set_title({text['ministries_title']!r})
fig.tight_layout()
plt.show()"""),
        md(text["labels"]),
        code("""labels = con.execute('''
    SELECT DISTINCT name_hy, name_en, name_ru
    FROM dim_budget_group
    WHERE lower(name_hy) LIKE ? OR lower(name_en) LIKE ? OR lower(name_ru) LIKE ?
    ORDER BY name_hy
    LIMIT 40
''', ['%կրթություն%', '%education%', '%образован%']).df()
labels"""),
        md(text["details"]),
        code(f"""details = con.execute('''
    SELECT group_code, subgroup_code, class_code, program_code,
           coalesce({ministry}, ministry_name_hy, ministry_code) AS ministry,
           coalesce({item}, item_name_hy, item_code) AS expense_item,
           adjusted_plan_value, amount_value, snapshot_date, file_id, row_num
    FROM v_budget_allocation
    WHERE budget_year = 2024
    ORDER BY adjusted_plan_value DESC NULLS LAST
    LIMIT 20
''').df()
details"""),
        md(text["contracts"]),
        code(f"""contracts = con.execute('''
    SELECT beneficiary_name_hy, count(*) AS contracts,
           sum(contract_value)::DOUBLE / 1e9 AS contract_bn,
           sum(paid_value)::DOUBLE / 1e9 AS paid_bn
    FROM procurement_contract
    WHERE budget_year = 2024
    GROUP BY beneficiary_name_hy
    ORDER BY sum(paid_value) DESC NULLS LAST
    LIMIT 15
''').df()
display(contracts)
plot_data = contracts.head(10).iloc[::-1]
fig, ax = plt.subplots(figsize=(11, 7))
ax.barh(plot_data['beneficiary_name_hy'], plot_data['paid_bn'].astype(float))
ax.set_xlabel({text['paid_bn']!r})
ax.set_title({text['contracts_title']!r})
fig.tight_layout()
plt.show()"""),
        md(text["attachments"]),
        code("""attachment_status = con.execute('''
    SELECT host, status, count(*) AS unique_urls, sum(size_bytes) AS downloaded_bytes
    FROM attachment_download
    GROUP BY host, status
    ORDER BY host, status
''').df()
display(attachment_status)
attachment_examples = con.execute('''
    SELECT c.beneficiary_name_hy, c.contract_group_id, c.contract_number,
           a.attachment_kind, a.original_reference, a.resolved_url, d.status AS download_status
    FROM procurement_contract c
    JOIN contract_attachment a
      ON a.budget_year = c.budget_year
     AND a.contract_group_id = c.contract_group_id
     AND a.contract_number = c.contract_number
    LEFT JOIN attachment_download d USING (resolved_url)
    WHERE c.budget_year = 2024
    LIMIT 20
''').df()
attachment_examples"""),
        md(text["lineage"]),
        code("""lineage = con.execute('''
    SELECT a.budget_year, a.row_num, a.file_id, r.attributes_json, f.url, f.sha256
    FROM budget_allocation a
    JOIN raw_xml_row r USING (file_id, row_num)
    JOIN meta_file f USING (file_id)
    WHERE a.budget_year = 2024
    LIMIT 1
''').df()
for column in lineage.columns:
    print(f'{column}: {lineage.iloc[0][column]}')"""),
        md(text["quality"]),
        code("""qc = con.execute('SELECT check_name, status, details FROM qc_summary ORDER BY check_name').df()
qc"""),
        md(text["close"]),
        code("""con.close()
if _workdir is not None:
    shutil.rmtree(_workdir)
print('Connection closed; temporary database removed' if _workdir else 'Connection closed')"""),
    ]
    notebook = nbformat.v4.new_notebook(cells=cells, metadata={"language_info": {"name": "python"}, "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
    path = ROOT / "docs" / lang / "examples.ipynb"
    path.parent.mkdir(parents=True, exist_ok=True)
    nbformat.write(notebook, path)
    print(path)


if __name__ == "__main__":
    for language in TEXT:
        generate(language)
