import html
import json
import re
from pathlib import Path

import constants

__version__ = "1.1.0"


def version_text_to_number(version: str) -> list:
    """バージョン情報の文字列を数字に変換する

    Args:
        version: バージョン情報の文字列

    Returns:
        数字のリスト
    """
    reg = r'([0-9]*?)\.([0-9]*?)\.([0-9]*?)$'
    result = re.match(reg, version)
    if result:
        return [int(result.group(1)), int(result.group(2)), int(result.group(3))]
    return [0, 0, 0]


file_path_list = Path("./").glob("*.txt")
release_notes = []

for file_path in file_path_list:
    with open(file_path, "r", encoding=constants.CHARACTER_ENCODING) as f:
        text = f.read()
        tbody = ""
        combining_flag = False  # セル結合フラグ

        reg_info = r'[\s\S]*?ver\.([\s\S]*?)\s\(([0-9/]{8,10})\)([\s\S]*?)\n([\s\S]*?)-{5,300}[\s\S]*?'
        for row in re.finditer(reg_info, text, re.MULTILINE):
            reg_title = r'.*?\[(.*?)\].*?'
            reg_title_result = re.match(reg_title, row.group(3))
            if reg_title_result:
                update_title = reg_title_result.group(1)
            else:
                update_title = ""

            release_notes.append({
                constants.JSON_KEY.date: row.group(2),
                constants.JSON_KEY.file_name: file_path.stem,
                constants.JSON_KEY.version: row.group(1),
                constants.JSON_KEY.title: update_title
            })

            indent_count = 3
            tbody += "\t" * indent_count + "<tr>\n"
            version_num_list = version_text_to_number(row.group(1))
            if version_num_list[2] == 0:                                                                # 新要素追加のアップデートなら
                if not combining_flag:                                                                  # 結合されたセルでなければ通常通り処理する
                    tbody += "\t" * (indent_count + 1) + '<td class="center">{}</td>\n'.format(update_title)
                else:                                                                                   # 結合されたセルの一番最初のバージョンなら更新タイトルを参照する
                    tbody = tbody.format(title=update_title)
                    combining_flag = False
            else:                                                                                       # バグ修正のアップデートなら
                if not combining_flag:                                                                  # 一番上のバージョンにタイトルセルを結合する
                    tbody += "\t" * (indent_count + 1) + '<td class="center" rowspan="{}">{}</td>\n'.format(version_num_list[2] + 1, "{title}")
                    combining_flag = True
            tbody += "\t" * (indent_count + 1) + '<td class="center">{}</td>\n'.format(row.group(1))    # バージョン
            datetime_str = re.sub(r'^(.*?)/(.*?)/(.*?)$', r'\1年\2月\3日', row.group(2))
            tbody += "\t" * (indent_count + 1) + '<td class="center">{}</td>\n'.format(datetime_str)    # 日付
            contents = row.group(4).rstrip("\n")                                                        # 更新内容
            contents = html.escape(contents, True)
            contents_list = contents.split("\n\n", 1)                                                   # 機能追加と不具合修正で分割する
            for i in range(len(contents_list)):
                contents_list[i] = contents_list[i].replace("\n", "<br>\n" + "\t" * (indent_count + 4))
            contents = constants.BOX_HTML.format(title="機能追加", color="royalblue", background_color="aliceblue", text=contents_list[0])
            if version_num_list[2] != 0:                                                                # 不具合修正だけのバージョンなら最初の塊から不具合修正にする
                contents = constants.BOX_HTML.format(title="不具合修正と調整", color="orange", background_color="lightgoldenrodyellow", text=contents_list[0])
            if len(contents_list) == 2:
                contents += constants.BOX_HTML.format(title="不具合修正と調整", color="orange", background_color="lightgoldenrodyellow", text=contents_list[1])
            tbody += "\t" * (indent_count + 1) + "<td>{}\n".format(contents) + "\t" * (indent_count + 1) + "</td>\n"
            tbody += "\t" * indent_count + "</tr>\n"

        table = constants.TABLE_HTML.format(tbody=tbody)
        html_text = constants.HTML_TEMPLATE.format(title="更新履歴", description="ツールの更新履歴", body=table, version=__version__)
        html_output_path = file_path.with_suffix(".html")
        with open(html_output_path, "w", encoding=constants.CHARACTER_ENCODING) as f:
            f.write(html_text)
        print("\n\n更新履歴を HTML へ変換しました\n{}\n".format(html_output_path))

json_str = json.dumps(release_notes, indent=4, ensure_ascii=False)  # 文字列として出力する
with open(constants.EXPORT_JSON_PATH, "w", encoding="utf-8") as f:
    f.write(json_str)                                               # ファイルに出力する
    print(f"読み込んだ全ての更新情報を json に出力しました\n{constants.EXPORT_JSON_PATH}\n")
