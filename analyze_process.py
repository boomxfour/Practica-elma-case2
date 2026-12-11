
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "students.csv"
df = pd.read_csv(DATA_FILE)
print("=" * 65)
print("АНАЛИЗ ЖУРНАЛА СОБЫТИЙ ЗАКУПОЧНОГО ПРОЦЕССА")
print("=" * 65)
df["EventIndex"] = pd.to_numeric(df["EventIndex"], errors="raise")
df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="raise")
df = df.sort_values(
    ["ProcessInstanceId", "EventIndex"]
).reset_index(drop=True)
required_columns = [
    "EventId",
    "ProcessInstanceId",
    "EventIndex",
    "ActivityId",
    "ActivityName",
    "EventType",
    "Timestamp",
]
missing_columns = [
    column for column in required_columns
    if column not in df.columns
]
if missing_columns:
    raise ValueError(
        f"В датасете отсутствуют столбцы: {missing_columns}"
    )
if df[required_columns].isnull().any().any():
    raise ValueError(
        "В обязательных полях обнаружены пропущенные значения."
    )
case_count = df["ProcessInstanceId"].nunique()
event_count = len(df)
activity_count = df["ActivityName"].nunique()
print("\nОБЩИЕ ПОКАЗАТЕЛИ")
print("-" * 65)
print(f"Количество событий: {event_count}")
print(f"Количество экземпляров процесса: {case_count}")
print(f"Количество видов активности: {activity_count}")
print(f"Количество уникальных EventId: {df['EventId'].nunique()}")
print("\nТИПЫ СОБЫТИЙ")
print("-" * 65)
print(df["EventType"].value_counts().to_string())
print("\nПРОВЕРКА УНИКАЛЬНОСТИ")
print("-" * 65)
print(f"Дубли EventId: {df['EventId'].duplicated().sum()}")
print(
    "Дубли EventIndex внутри экземпляров: "
    f"{df.duplicated(['ProcessInstanceId', 'EventIndex']).sum()}"
)
activity_mapping_count = (
    df.groupby("ActivityId")["ActivityName"].nunique()
)
print(
    "ActivityId с несколькими названиями: "
    f"{(activity_mapping_count > 1).sum()}"
)
print("\nПРОВЕРКА ЗАВЕРШЕНА")
print("\n\nАНАЛИЗ МАРШРУТОВ ПРОЦЕССА")
print("=" * 65)
case_routes = (
    df.groupby("ProcessInstanceId")["ActivityName"]
    .apply(list)
)
route_counts = case_routes.apply(
    lambda route: " > ".join(route)
).value_counts()
variants = pd.DataFrame({
    "Route": route_counts.index,
    "NumberOfCases": route_counts.values
})
variants.insert(
    0,
    "Variant",
    [f"V{i:03d}" for i in range(1, len(variants) + 1)]
)
variants["Share"] = (
    variants["NumberOfCases"] / case_count
)
variants.to_csv(
    BASE_DIR / "variants.csv",
    index=False,
    encoding="utf-8-sig"
)
print(f"Количество уникальных маршрутов: {len(variants)}")
print(f"Сумма экземпляров по всем маршрутам: {variants['NumberOfCases'].sum()}")
print("\nТАБЛИЦА ВАРИАНТОВ")
print("-" * 65)
for _, row in variants.iterrows():
    print(
        f"{row['Variant']}: "
        f"{row['NumberOfCases']} экземпляров "
        f"({row['Share']:.1%})"
    )
    print(f"  {row['Route']}")
print("\n\nЧАСТОТА АКТИВНОСТЕЙ")
print("=" * 65)
activity_stats = (
    df.groupby("ActivityName")
    .agg(
        EventCount=("EventId", "count"),
        CaseCount=("ProcessInstanceId", "nunique")
    )
    .sort_values("EventCount", ascending=False)
)
activity_stats["CaseShare"] = (
    activity_stats["CaseCount"] / case_count
)
activity_stats.to_csv(
    BASE_DIR / "activity_statistics.csv",
    encoding="utf-8-sig"
)
print(activity_stats.to_string())
print("\n\nПЕРЕХОДЫ МЕЖДУ АКТИВНОСТЯМИ")
print("=" * 65)
transition_records = []
for process_id, route in case_routes.items():
    for source, target in zip(route[:-1], route[1:]):
        transition_records.append({
            "ProcessInstanceId": process_id,
            "SourceActivity": source,
            "TargetActivity": target
        })
transition_events = pd.DataFrame(transition_records)
transition_stats = (
    transition_events
    .groupby(["SourceActivity", "TargetActivity"])
    .agg(
        NumberOfOccurrences=("ProcessInstanceId", "size"),
        NumberOfCases=("ProcessInstanceId", "nunique")
    )
    .reset_index()
    .sort_values(
        "NumberOfOccurrences",
        ascending=False
    )
)
transition_stats.to_csv(
    BASE_DIR / "transition_statistics.csv",
    index=False,
    encoding="utf-8-sig"
)
student_transitions = transition_stats[
    ["SourceActivity", "TargetActivity"]
].drop_duplicates()

student_transitions.to_csv(
    Path(__file__).resolve().parent / "student_transitions.csv",
    index=False,
    encoding="utf-8-sig"
)

print("Файл student_transitions.csv успешно создан.")
print(f"Количество уникальных переходов: {len(transition_stats)}")
print(transition_stats.to_string(index=False))
print("\nФАЙЛЫ С РЕЗУЛЬТАТАМИ СОХРАНЕНЫ")
print("- variants.csv")
print("- activity_statistics.csv")
print("- transition_statistics.csv")
print("\n\nАНАЛИЗ ВЕТВЛЕНИЙ ПРОЦЕССА")
print("=" * 65)
branch_stats = (
    transition_stats
    .groupby("SourceActivity")
    .agg(
        TargetCount=("TargetActivity", "nunique"),
        OutgoingOccurrences=("NumberOfOccurrences", "sum")
    )
    .reset_index()
)
branch_stats = branch_stats[
    branch_stats["TargetCount"] > 1
].sort_values("TargetCount", ascending=False)
print("Активности, после которых возможны разные переходы:")
print(branch_stats.to_string(index=False))
branch_stats.to_csv(
    BASE_DIR / "branch_statistics.csv",
    index=False,
    encoding="utf-8-sig"
)
print("\n\nНАЧАЛА И ЗАВЕРШЕНИЯ ПРОЦЕССА")
print("=" * 65)
starts = case_routes.apply(lambda route: route[0]).value_counts()
ends = case_routes.apply(lambda route: route[-1]).value_counts()
print("\nНачальные активности:")
print(starts.to_string())
print("\nКонечные активности:")
print(ends.to_string())
print("\n\nАНАЛИЗ ВОЗВРАТОВ И ПОВТОРЕНИЙ")
print("=" * 65)
task_events = df[df["EventType"] == "task_completed"].copy()
repetition_table = (
    task_events
    .groupby(["ProcessInstanceId", "ActivityName"])
    .size()
    .reset_index(name="ExecutionCount")
)
repeated = repetition_table[
    repetition_table["ExecutionCount"] > 1
].copy()
if repeated.empty:
    print("Повторные выполнения не обнаружены.")
else:
    repetition_stats = (
        repeated
        .groupby("ActivityName")
        .agg(
            CasesWithRepetition=("ProcessInstanceId", "nunique"),
            TotalExecutions=("ExecutionCount", "sum")
        )
        .reset_index()
    )
    repetition_stats["AdditionalExecutions"] = (
        repetition_stats["TotalExecutions"]
        - repetition_stats["CasesWithRepetition"]
    )
    print("Активности с повторными выполнениями:")
    print(repetition_stats.to_string(index=False))
    repetition_stats.to_csv(
        BASE_DIR / "repetition_statistics.csv",
        index=False,
        encoding="utf-8-sig"
    )
print(
    "\nВсего экземпляров с повторными выполнениями задач: "
    f"{repeated['ProcessInstanceId'].nunique()}"
    if not repeated.empty
    else "\nВсего экземпляров с повторными выполнениями задач: 0"
)
print("\n\nКОНТРОЛЬНЫЕ ПРОВЕРКИ")
print("=" * 65)
print(
    "Сумма долей вариантов: "
    f"{variants['Share'].sum():.3f}"
)
print(
    "Сумма экземпляров по конечным событиям: "
    f"{ends.sum()}"
)
print(
    "Количество экземпляров с началом процесса: "
    f"{len(starts) and case_routes.shape[0]}"
)
print("\nАнализ завершён.")