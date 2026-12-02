# @author: YuZhangWang
# @date: 2025-12-08 13:09:58
# @link: https://yuzhang.wang/

import pandas as pd
from pathlib import Path
from typing import Optional, Tuple


def FindBusiestFloorAndMonth(ExcelPath: Path) -> Optional[Tuple[str, str, int]]:
    """Return the floor and month with the highest total passenger flow."""
    if not ExcelPath.is_file():
        print(f"数据文件不存在：{ExcelPath}")
        return None

    PassengerFlow = pd.read_excel(ExcelPath)
    RequiredColumns = {"楼层", "月", "客流"}
    MissingColumns = RequiredColumns.difference(PassengerFlow.columns)
    if MissingColumns:
        print("数据缺少必要字段：" + "、".join(sorted(MissingColumns)))
        return None

    PassengerFlow = PassengerFlow.loc[:, ["楼层", "月", "客流"]].copy()
    PassengerFlow["客流"] = pd.to_numeric(PassengerFlow["客流"], errors="coerce")
    PassengerFlow = PassengerFlow.dropna(subset=["楼层", "月", "客流"])

    if PassengerFlow.empty:
        print("数据中没有可统计的有效客流记录。")
        return None

    MonthlySummary = (
        PassengerFlow.groupby(["楼层", "月"], as_index=False)["客流"]
        .sum()
        .sort_values(["客流", "楼层", "月"], ascending=[False, True, True])
    )
    BusiestRecord = MonthlySummary.iloc[0]
    return (
        str(BusiestRecord["楼层"]),
        str(BusiestRecord["月"]),
        int(BusiestRecord["客流"]),
    )


if __name__ == "__main__":
    DataFile = Path(__file__).with_name("flow data.xlsx")
    Result = FindBusiestFloorAndMonth(DataFile)
    if Result is not None:
        Floor, Month, PassengerCount = Result
        print(f"第{Floor}层在{Month}月份客流量最大，共{PassengerCount}人次。")
