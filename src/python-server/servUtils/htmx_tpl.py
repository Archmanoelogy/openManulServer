# -*- coding: UTF-8 -*-
import re
from html import escape
from datetime import datetime

regexpr_year = re.compile(r"^((~/)?)([0-9\.QS\?]+)((/?~)?)$")
date_map = {"Q1": "02.14", "Q2": "05.15", "Q3": "08.15", "Q4": "11.15", "S1": "03.21", "S2": "06.22", "S3": "09.23", "S4": "12.22"}

def __auto_lang(desc, lang, lang_order=None):
    if type(desc)==str:
        return(desc)
    elif type(desc)==dict:
        if lang in desc:
            return(desc[lang])
        else:
            if lang_order == None:
                return(list(desc.values())[0])
            else:
                return([desc.get(l) for l in lang_order][0])
    else:
        raise Exception(f"language format error: dict or str expected but {type(desc)} found")
        
def __lifetime(desc, lang):
    year_texts = desc.get('year_1', "?"), desc.get('year_2', "")
    translated = []
    for year in year_texts:
        search = regexpr_year.search(year)
        if search:
            grps =  search.groups()
            if '~/' in grps:
                translated.append("before %s"%(grps[2],))
            elif '/~' in grps:
                translated.append("after %s"%(grps[2],))
            elif '~' in grps:
                translated.append("about %s"%(grps[2],))
            else:
                translated.append(grps[2])
        else:
            translated.append(year)
    if translated[0]=="?" and year_texts[1]=="":
        result = ""
    else:
        result = " - ".join(translated)
    season_and_quarter = {'.S1': ' spring', '.S2': ' summer', '.S3': ' fall', '.S4': ' winter', \
                          '.Q1': ' 1st quarter', '.Q2': ' 2nd quarter', '.Q3': ' 3rd quarter', '.Q4': ' 4th quarter'}
    result = re.sub(r'\.[SQ][1-4]', lambda x: season_and_quarter[x.group(0)], result)
    return(result)

def __default_image(indv):
    if "ImgID" in indv:
        return(f"""/image/manul/{indv.get("ImgID","")}.png""")
    else:
        rand_id = sum([i for i in indv["ID"].encode()]) % 4
        return("/resource/default_%02d.png"%(rand_id,))

def fmt_card(indv, tab, lang):
    if "name" not in indv: raise Exception(f"""manul ID: {indv["ID"]} has no name.""")
    image_src = __default_image(indv)
    htmx = f"""
    <section class="card">
        <a class="bm" name="{indv["ID"]}" href="/{lang}/{tab}/{indv["ID"]}">
            <div class="card-inner">
                <div class="card-face card-front">
                    <img class="card-image" src="{image_src}" alt="">
                    <div class="card-overlay">
                        <h2 class="card-title">{__auto_lang(indv["name"], lang)}</h2>
                        <p class="card-description">{__lifetime(indv, lang)}</p>
                    </div>
                </div>
                <div class="card-face card-back">
                    <h2 class="card-title">{__auto_lang(indv["name"], lang)}</h2>
                    <p class="card-description">{__auto_lang(indv.get("info",{"_":""}), lang)}</p>
                </div>
            </div>
        </a>
    </section>
    """
    return(htmx)

def fmt_gallery(images, lang):
    sections = []
    for img in images:
        author = img.get("author", "")
        date = __lifetime({"year_1": img.get("date", ""), "year_2":""}, lang).replace(" - ", "")
        section = f"""
        <section class="card">
            <a class="bm" name="{img["ImgID"]}" href="{img["link"]}">
                <div class="card-inner">
                    <div class="card-face card-front">
                        <img class="card-image" src="/image/manul/{img["ImgID"]}.png" alt="">
                        <div class="card-overlay">
                            <h2 class="card-title"></h2>
                            <p class="card-description"></p>
                        </div>
                    </div>
                    <div class="card-face card-back">
                        <h2 class="card-title">{author}</h2>
                        <p class="card-description">{date}</p>
                    </div>
                </div>
            </a>
        </section>
        """
        sections.append(section)
    return("\n".join(sections))



def fmt_info(indv, zoos, lang):
    if "name" not in indv: raise Exception(f"""manul ID: {indv["ID"]} has no name.""")
    alias = indv.get("alias")
    if type(alias) == dict:
        alias_items = []
        for k in alias:
            alias_items += alias[k]
        alias_ul = [u"<li>%s</li>"%(item,) for item in alias_items]
        alias_div = f"""
        <div class="info-alias">
            <span>昵称：</span>
            <ul>{u"".join(alias_ul)}</ul>
        </div>
        """
    else:
        alias_div = u""
    
    residents = indv.get("residents")
    if type(residents) == list:
        residents_ul = []
        for place in residents:
            t1 = place.get("from", "")
            if t1 == "birth": t1 = indv.get("year_1","?")
            t2 = place.get("to", "")
            if t2 == "death": t2 = indv.get("year_2","?")
            duration = __lifetime({"year_1": t1,"year_2": t2}, lang)
            if "nature" in place:
                residents_ul.append(f"""<li><a class="info-nature"><span>{__auto_lang(place["nature"], lang)}</span><span>{duration}</span></a></li>""")
            elif "zoo" in place:
                zooID = place["zoo"]
                if zooID not in zoos:
                    raise Exception(u"Zoo ID Not Found.")
                zoo_name = __auto_lang(zoos[zooID]["name"], lang)
                residents_ul.append(f"""<li><a class="info-zoo"><span>{zoo_name}</span><span>{duration}</span></a></li>""") #zoos[zooID] needed
            else:
                pass
        residents_div = f"""
        <div class="info-residents">
            <span>旅居：</span>
            <ul>{u"".join(residents_ul)}</ul>
        </div>
        """
    else:
        residents_div = u""
    
    links = indv.get("links")
    if type(links) == list:
        links_ul = []
        for lnk in links:
            links_ul.append(f"""<li><a  href="{escape(lnk.get("href","."))}">{lnk.get("title","[ref]")}</a></li>""")
        links_div = f"""
        <div class="info-links">
            <span>链接：</span>
            <ul>{u"".join(links_ul)}</ul>
        </div>
        """
    else:
        links_div = u""
        
    image_src = __default_image(indv)
    htmx = f"""
    <section class="info">
        <h2 class="info-title">{__auto_lang(indv["name"], lang)}</h2>
        <p class="info-year">{__lifetime(indv, lang)}</p>
        {alias_div}
        <div class="info-image">
            <img src="{image_src}" alt="">
            <span>图源：</span><a href="{escape(indv.get("ImgLink",""))}">{indv.get("ImgAuthor","")}</a>
        </div>
        <a class="bm" name="{indv["ID"]}">
        <div class="info-detail">{__auto_lang(indv.get("info",{"_":""}), lang)}</div>
        </a>
        {residents_div}
        <span>亲缘：</span>
        <div class="info-relats" hx-get="/{lang}/tree/{indv["ID"]}?tab=view" hx-trigger="load" hx-target="this"></div>
        <span>图集：</span>
        <div class="info-gallery" hx-get="/{lang}/gallery?id={indv["ID"]}" hx-trigger="load" hx-target="this"></div>
        {links_div}
    </section>
    <div class="switch">
        <a class="switch" title="Tree" onclick="location.replace(location.href.replace('view', 'tree'))"><i class="fa fa-sitemap"></i></a>
    </div>
    """
    return(htmx)

def fmt_tree(nodes, links, manuls, tab, lang):
    ncol = max([x[1] for x in nodes]) + 1
    nrow = max([x[2] for x in nodes]) + 1
    
    sections = []
    for node in nodes:
        manul_id = node[0]
        x = node[1]
        y = node[2]
        indv = manuls[manul_id]
        section = fmt_card(indv, tab, lang)
        section = section.replace("""<section class="card">""", f"""<section class="card" style="--x:{x};--y:{y};">""")
        sections.append(section)
    
    if len(sections)<=1:
        htmx = """
        <div class="treeview" style="--ncol:1;--nrow:1;">
        <p class="empty">No relations in openManul Dataset yet.</p>
        </div>
        </div>
        <div class="switch">
            <a class="switch" title="View" onclick="location.replace(location.href.replace('tree', 'view'))"><i class="fa fa-id-card"></i></a>
        </div>
        """
        return(htmx)
    section_doms = "\n".join(sections)
    
    paths_h = []
    paths_v = []
    for link in links:
        rr = 0.075
        x0, y0 = link[0:2]
        x1, y1 = link[2:4]
        yh = max(y0, y1) - 0.5
        xd = 1 if x1>x0 else -1 if x1<x0 else 0
        yd = 1 if y1>y0 else -1 if y1<y0 else 0
        path_h = f"""<path d="M{x0},{y0} L{x0},{yh-yd*rr} Q{x0},{yh},{x0+xd*rr},{yh} L{x1-xd*rr},{yh} Q{x1},{yh},{x1},{yh+yd*rr} L{x1},{y1}"></path>"""
        paths_h.append(path_h)
        path_v = f"""<path d="M{y0},{x0} L{yh-yd*rr},{x0} Q{yh},{x0},{yh},{x0+xd*rr} L{yh},{x1-xd*rr} Q{yh},{x1},{yh+yd*rr},{x1} L{y1},{x1}"></path>"""
        paths_v.append(path_v)
        
    path_doms_h = "\n".join(paths_h)
    path_doms_v = "\n".join(paths_v)
    
    htmx = f"""
    <div class="treeview" style="--ncol:{ncol};--nrow:{nrow};">
    {section_doms}
    <svg class="horizontal" viewbox="-0.5 -0.5 {ncol} {nrow}">
    {path_doms_h}
    </svg>
    <svg class="vertical" viewbox="-0.5 -0.5 {nrow} {ncol}">
    {path_doms_v}
    </svg>
    </div>
    <div class="switch">
        <a class="switch" title="Zoom reset" onclick="treeview_zoomTo(this, 1.0)"><i class="fa fa-refresh"></i></a>
        <a class="switch" title="Zoom out" onclick="treeview_zoom(this, 0.8)"><i class="fa fa-search-minus"></i></a>
        <a class="switch" title="Zoom in" onclick="treeview_zoom(this, 1.25)"><i class="fa fa-search-plus"></i></a>
        <a class="switch" title="View" onclick="location.replace(location.href.replace('tree', 'view'))"><i class="fa fa-id-card"></i></a>
    </div>
    <script>
    treeview_scrollInto(`{nodes[0][0]}`);
    </script>
    """
    return(htmx)

def __decodeDate(date):
    """
    2025.02 -> 2025.02.15 -> 2025 + 1/12.0 + 14/12.0/32.0 = 2025.1224
    2013.S2 -> 2013.06.22 -> 2013 + 5/12.0 + 21/12.0/32.0 = 2013.4714
    ~/ /~ ~ will be omit
    """
    if not date: return(0)
    search = regexpr_year.search(date)
    if not search: return([])
    date_point = search.group(3)
    year, month, day = (date_point.split(".")+[None]*3)[:3]
    if not year: return(0)
    result = int(year)
    if not month: return(result)
    if month in date_map.keys():
        month, day = date_map[month].split(".")
    result += (int(month)-1)/12.0
    if not day: return(result)
    result += (int(day)-1)/12.0/32.0
    return(result)

def fmt_timeline(manuls, zoos, lang):
    residents = [m for m in manuls.values() if "residents" in m]
    print([m["ID"] for m in residents])
    sections = []
    t_min = float('+inf')
    t_max = float('-inf')
    for m in residents:
        manul_id = m["ID"]
        indv = manuls[manul_id]
        text_name = __auto_lang(indv["name"], lang)
        segments = []
        zoo_ids = []
        for res_info in indv.get("residents", []):
            text_duration = __lifetime(indv, lang)
            if "nature" in res_info:
                text_zoo = __auto_lang(res_info["nature"], lang)
                zoo_id = "The-Wild"
            else:
                zoo_id = res_info["zoo"]
                zoo = zoos[zoo_id]["name"]
                text_zoo = __auto_lang(zoo, lang)
            _from = res_info.get("from")
            _to   = res_info.get("to")
            if _from == "birth": _from = indv.get("year_1")
            if _to   == "death": _to   = indv.get("year_2")
            if _from and not _to:
                _to = datetime.now().strftime("%Y.%m.%d")
            t1 = __decodeDate(_from)
            t2 = __decodeDate(_to)
            if not 0 < t1 < t2: continue
            if t_max < t2: t_max = t2
            if t_min > t1: t_min = t1
            segment = f"""
            <div class="timeline-segment" style="--l:{t1};--r:{t2};">
                <p></p>
                <p class="zoo">{text_zoo}</p>
                <p class="bar"></p>
                <p></p>
            </div>
            """
            segments.append(segment)
            zoo_ids.append(" "+zoo_id)
        url_image = __default_image(indv)
        segments_dom = "\n".join(segments)
        class_list = "".join(zoo_ids)
        section = f"""
        <section class="timeline{class_list}" name="{manul_id}">
            <div class="timeline-title">
                <a class="bm" name="{manul_id}" href="/{lang}/timeline/{manul_id}">
                <img src="{url_image}" alt="">
                <div>{text_name}</div>
                </a>
            </div>
            <div class="timeline-segments">
                {segments_dom}
            </div>
        </section>
        """
        sections.append(section)
    sections_dom = "\n".join(sections)
    scale_svg = "<svg></svg>"
    htmx = f"""
    <sections class="timeline" style="--min:{t_min};--max:{t_max};--omin:{t_min};--omax:{t_max};">
    {sections_dom}
    {scale_svg}
    </sections>
    <div class="switch">
        <a class="switch" title="Zoom out" onclick="timeline_zoom(this, 1.25)"><i class="fa fa-search-minus"></i></a>
        <a class="switch" title="Zoom in" onclick="timeline_zoom(this, 0.8)"><i class="fa fa-search-plus"></i></a>
        <a class="switch" title="Pan backward" onclick="timeline_pan(this, -0.5)"><i class="fa fa-arrow-left"></i></a>
        <a class="switch" title="Pan forward" onclick="timeline_pan(this, +0.5)"><i class="fa fa-arrow-right"></i></a>
    </div>
    <script>
    const timeline = document.querySelector('sections.timeline');
    timeline_scale_update(timeline);
    </script>
    """
    return(htmx)

def __sorter_zoo(zoo):
    if zoo.get("lat"):
        return(zoo.get("ID",""))
    else:
        return("\x00")

def fmt_zoo_filter(zoos, lang):
    li_list = []
    for zoo in sorted(zoos, key=__sorter_zoo):
        li_list.append(f"""
                    <li><a name="{zoo["ID"]}" onclick="nav_zoo_toggled(this);">{__auto_lang(zoo["name"], lang)}</a></li>
        """)
    li_list_dom = "".join(li_list)
    title = u"动物园列表"
    htmx = f"""
    <details class="nav-group" open>
        <summary>
            <h2>{title}</h2>
            <span class="summary-actions">
                <button type="button" class="summary-btn" title="Select all" onclick="nav_selectAll(this, event)"><i class="fa fa-check-square-o"></i></button>
                <button type="button" class="summary-btn" title="Deselect all" onclick="nav_deselectAll(this, event)"><i class="fa fa-square-o"></i></button>
                <i class="fa fa-chevron-down toggle-icon"></i>
            </span>
        </summary>
        <div class="collapsible-wrapper">
            <ul class="zoo-filter">
                {li_list_dom}
            </ul>
        </div>
    </details>
    """
    return(htmx)
    
def fmt_indiv_nav(manuls, tab, lang):
    li_group = {}
    li_list = []
    manul_ids = list(manuls)
    manul_ids.sort(key=lambda x:x.get("ID",""))
    for manul in manul_ids:
        group_title = manul["ID"][0]
        year_1 = manul.get("year_1", None)
        year_sub = ", "+year_1[:4] if year_1 else ""
        li_dom = f"""
                    <li><a href="/{lang}/{tab}/{manul["ID"]}" name="{manul["ID"]}">{__auto_lang(manul["name"], lang)+year_sub}</a></li>
        """
        li_group[group_title] = li_group.get(group_title, []) + [li_dom]
    li_group_doms = []
    sorted_title = list(li_group.keys())
    sorted_title.sort()
    for group_title in sorted_title:
        li_list_dom = "\n".join(li_group[group_title])
        li_group_doms.append(f"""
        <details class="nav-group">
            <summary>
                <h2>{group_title}</h2>
            </summary>
            <div class="collapsible-wrapper">
                <ul class="manul">
                    {li_list_dom}
                </ul>
            </div>
        </details>
        """)
    return("\n".join(li_group_doms))

def fmt_map(lang):
    return(f"""
    <canvas class="globe" id="globe"></canvas>
    <div id="markers-container" hx-get="/{lang}/globe/markers" hx-trigger="load" hx-target="this"></div>
    <div id="popup-container"></div>
    <script defer>run_globe();</script>
    """)

def fmt_zoo_markers(zoos, lang):
    zoo_markers = []
    for zoo in zoos:
        zoo_name = __auto_lang(zoo["name"], lang, zoo.get("lang_order"))
        zoo_lat = zoo.get("lat")
        zoo_lng = zoo.get("lng")
        zoo_id = zoo.get("ID")
        zoo_marker = f"""
        <div class="marker" lat={zoo_lat} lng={zoo_lng}>
            <a>{zoo_name}</a>
            <button class="marker-btn" hx-get="/{lang}/zoo/{zoo_id}" hx-target="#popup-container" hx-swap="innerHTML" />
        </div>
        """
        if zoo_lat and zoo_lng:
            zoo_markers.append(zoo_marker)
    return("\n".join(zoo_markers))

def fmt_zoo_info(zoo, lang):
    return(f"""
    <a href={escape(zoo.get("zoo_site",""))}>{__auto_lang(zoo["name"], lang)}</a>
    """)
