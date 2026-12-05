# -*- coding: UTF-8 -*-
import re

_translation = {
    #en is by default
    "en": {
        u"[[tab:List]]": u"List",
        u"[[tab:Map]]": u"Map",
        u"[[tab:Timeline]]": u"Timeline",
        u"[[tab:Contribute]]": u"Contribute",
        u"[[meta:Name]]": u"Archmanoelogy | OpenManul Dataset",
        u"[[meta:Description]]": u"OpenManul is a dataset about manul and maybe more to which everyone can contribute. If wanting to edit, check out github repo Archmanoelogy:openManul for more information.",
    },
    "zh": {
        u"[[tab:List]]": u"列表",
        u"[[tab:Map]]": u"地图",
        u"[[tab:Timeline]]": u"时间线",
        u"[[tab:Contribute]]": u"参与贡献",
        u"[[meta:Name]]": u"Archmanoelogy | OpenManul Dataset",
        u"[[meta:Description]]": u"OpenManul 是一个关于兔狲（Manul）及更多内容的数据集，所有人都可以为其贡献力量。如果您想参与编辑，请查看 GitHub 仓库 Archmanoelogy:openManul 获取更多信息。",
    },
    "ru": {
        u"[[tab:List]]": u"Список",
        u"[[tab:Map]]": u"Карта",
        u"[[tab:Timeline]]": u"Хронология",
        u"[[tab:Contribute]]": u"Внести вклад",
        u"[[meta:Name]]": u"Archmanoelogy | Набор данных OpenManul",
        u"[[meta:Description]]": u"OpenManul — это набор данных о манулах (и не только), в который может внести свой вклад каждый. Если вы хотите отредактировать информацию, перейдите в репозиторий GitHub Archmanoelogy:openManul для получения подробностей.",
    },
    "ja": {
        u"[[tab:List]]": u"リスト",
        u"[[tab:Map]]": u"マップ",
        u"[[tab:Timeline]]": u"タイムライン",
        u"[[tab:Contribute]]": u"貢献する",
        u"[[meta:Name]]": u"Archmanoelogy | OpenManul データセット",
        u"[[meta:Description]]": u"OpenManulは、誰でも貢献できるマヌルネコ（そしてそれ以上）に関するデータセットです。編集を希望される方は、GitHubリポジトリ Archmanoelogy:openManul をご確認ください。",
    },
}

_regexpr = re.compile(r'\[\[(.*?)\]\]')

def translate_html(html_content, lang):
    lang_dict = _translation.get(lang, {})
    default_dict = _translation["en"]
    def replace_match(match):
        key = f"[[{match.group(1)}]]"
        if key in lang_dict:
            return lang_dict[key]
        else:
            return default_dict[key] # raise exception if "en" don't have translation
    return _regexpr.sub(replace_match, html_content)

