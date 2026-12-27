# -*- coding: UTF-8 -*-
import os
import sys
import re
import json
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import servUtils.htmx_tpl as hx
import servUtils.i18n as i18n
import dataUtils.dataService as datServ


HOST = "0.0.0.0"
PORT = 8080

class OpenManulHTTPRequestHandler(SimpleHTTPRequestHandler):
    """自定义请求处理器，添加 UTF-8 编码响应头与基础 MIME 类型支持"""
    def do_GET(self):
        req = urlparse(self.path)
        _path = req.path.lstrip("/")
        _fragment = req.fragment
        _querys = parse_qs(req.query)
        _is_htmx = self.headers.get('Hx-Request') == 'true'
        _split_path = _path.split("/")
        print(_split_path)
        
        # css, js
        if self.path.endswith((".js", ".css", "json", ".icon")):
            super().do_GET()
            return
        elif _split_path[0] == "timeline.html":
            print("timeline", "test")
            super().do_GET()
            return
        
        # keywords
        if _split_path[0] == "image":
            '''image/manul/{imgID}'''
            pic_path = "/".join([om_data_dir, "data", "individuals", _split_path[1], "image", _split_path[2]])
            if not os.path.exists(pic_path):
                pic_path = "/".join([om_serv_dir, "template", "resource", "profile.png"])
            print("image", pic_path)
            with open(pic_path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return
        elif _split_path[0] == "reference":
            '''reference/manul/{ID}/{ref_id}'''
            try:
                # _split_path[1] == "manul"
                manul_id   = _split_path[2]
                ref_id_str = _split_path[3]
                indv = om_database.getIndividualByID(manul_id)
                ref_idx = int(ref_id_str) - 1
                redirection_url = indv["links"][ref_idx]["href"]
                print("reference", redirection_url)
                self.send_response(302)
                self.send_header("Location", redirection_url)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            except:
                self.send_error(404, "Reference not found")
                return
        elif _split_path[0] == "resource":
            '''resource/{file}'''
            resource_name = _split_path[1].lower()
            res_path = "/".join([om_serv_dir, "template", "resource", resource_name])
            if os.path.exists(res_path) and resource_name.endswith('.png'):
                print("resource", resource_name)
                with open(res_path, "rb") as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return
            else:
                print("resource", 'not-found')
                self.send_error(404, "Resource not found")
                return
        elif _split_path[0] == "data":
            data_entry = _split_path[1]
            print("data", data_entry)
            if data_entry == "zoos":
                '''data/zoos'''
                zoo_list = []
                for zoo in om_database.zoos:
                    z = om_database.zoos[zoo]
                    zid = z.get("ID")
                    lat = z.get("lat")
                    lng = z.get("lng")
                    if lat and lng:
                        zoo_list.append([zid, lat, lng])
                content = json.dumps(zoo_list).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return
            else:
                self.send_error(404, "Data not found")
                return
        
        # redirect
        if _split_path[0] == "":
            self.send_response(302)
            self.send_header("Location", "/en/list")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        elif _split_path[0].lower() not in ("zh", "en", "ru", "ja"):
            self.send_response(302)
            self.send_header("Location", f"/en/{_path}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        elif len(_split_path)==1:
            self.send_response(302)
            self.send_header("Location", f"/{_path}/list")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        
        _lang = _split_path.pop(0).lower()
        if len(_split_path)<1 or _split_path[0] == "": _split_path[0] = "list"
        print(_lang)
        
        # html & htmx
        if _split_path[0] == "gallery":
            '''/gallery/{ID}'''
            id = _querys.get("id", [None])[0]
            if id:
                print("gallery", id)
                images = om_database.getIndividual_images(id).values()
            else:
                print("gallery", "--no-id")
                images = []
            html_snippet = hx.fmt_gallery(images, _lang)
        elif _split_path[0] == "nav":
            nav_title = _split_path[1] if len(_split_path)>1 else "zoo"
            if nav_title == "manul":
                print("nav", "manul")
                nav_indv_link = _split_path[2] if len(_split_path)>2 else "view"
                manuls = om_database.getIndividuals().values()
                html_snippet = hx.fmt_indiv_nav(manuls, nav_indv_link, _lang)
            else:
                # /nav/zoo
                print("nav", "zoo")
                zoos = om_database.getZoos().values()
                html_snippet = hx.fmt_zoo_filter(zoos, _lang)
        elif _split_path[0] == "globe":
            globe_title = _split_path[1] if len(_split_path)>1 else "markers"
            if globe_title == "markers":
                zoos = om_database.getZoos().values()
                html_snippet = hx.fmt_zoo_markers(zoos, _lang)
            else:
                html_snippet = ""
        elif _split_path[0] in ('list', 'view', 'tree', 'map', 'zoo', 'timeline'):
            if _is_htmx:
                print(_split_path[0], "htmx")
                tab = _split_path[0]
                param = _split_path[1] if len(_split_path)>1 else None
                if tab == "tree":
                    if param:
                        tab = _querys.get("tab", ["tree"])[0]
                        nodes, links = om_database.getTreeGridByID(param)
                        html_snippet = hx.fmt_tree(nodes, links, om_database.manuls, tab, _lang)
                    else:
                        html_snippet = "<p>please select an individual.</p>"
                elif tab == "view":
                    manul = om_database.getIndividualByID(param)
                    if manul:
                        print("view", manul["ID"])
                        zoos = om_database.getZoos()
                        html_snippet = hx.fmt_info(manul, zoos, _lang)
                    else:
                        print("view", "ID not found")
                        real_id = om_database.former_ids.get(param)
                        if real_id:
                            manul = om_database.getIndividualByID(real_id)
                            zoos = om_database.getZoos()
                            html_snippet = hx.fmt_info(manul, zoos, _lang)
                        else:    
                            html_snippet = f"<p>ID {param} not found.</p>"
                elif tab == "list":
                    related_to = _querys.get("related_to", [None])[0]
                    if related_to:
                        print("list", related_to)
                        manuls = om_database.getIndividualsRelatedTo(related_to).values()
                    else:
                        print("list", "-all")
                        manuls = om_database.getIndividuals().values()
                    manul_sections = []
                    for manul in manuls:
                        manul_section = hx.fmt_card(manul, "view", _lang)
                        manul_sections.append(manul_section)
                    html_snippet = "".join(manul_sections)
                elif tab == "map":
                    html_snippet = hx.fmt_map(_lang)
                elif tab == "zoo":
                    zoo = om_database.getZooByID(param)
                    if zoo:
                        print("zoo", zoo["ID"])
                        zoos = om_database.getZoos()
                        html_snippet = hx.fmt_zoo_info(zoo, _lang)
                    else:
                        print("zoo", "ID not found") 
                        html_snippet = f"<p>ID {param} not found.</p>"
                elif tab == "timeline":
                    manuls = om_database.getIndividuals()
                    zoos = om_database.getZoos()
                    html_snippet = hx.fmt_timeline(manuls, zoos, _lang)
                else:
                    super().do_GET()
                    return
            else:
                print(_split_path[0], "page")
                tab = _split_path[0]
                param = _split_path[1] if len(_split_path)>1 else "None"
                html_snippet = om_page_template
                html_snippet = html_snippet.replace("[[tab_title]]", tab.title())
                html_snippet = html_snippet.replace("[[language]]", f"/{_lang}")
                if tab == "view":
                    html_snippet = html_snippet.replace("[[aside_htmx_url]]", "/nav/manul/view")
                    html_snippet = html_snippet.replace("[[article_htmx_url]]", f"/view/{param}")
                elif tab == "tree":
                    html_snippet = html_snippet.replace("[[aside_htmx_url]]", "/nav/manul/tree")
                    html_snippet = html_snippet.replace("[[article_htmx_url]]", f"/tree/{param}")
                elif tab == "map":
                    html_snippet = html_snippet.replace("[[aside_htmx_url]]", "/nav")
                    html_snippet = html_snippet.replace("[[article_htmx_url]]", f"/map")
                elif tab == "zoo":
                    html_snippet = html_snippet.replace("[[aside_htmx_url]]", "/nav")
                    html_snippet = html_snippet.replace("[[article_htmx_url]]", f"/zoo/{param}")
                elif tab == 'timeline':
                    html_snippet = html_snippet.replace("[[aside_htmx_url]]", "/nav")
                    html_snippet = html_snippet.replace("[[article_htmx_url]]", f"/timeline/{param}")
                else:
                    #list
                    html_snippet = html_snippet.replace("[[aside_htmx_url]]", "/nav")
                    html_snippet = html_snippet.replace("[[article_htmx_url]]", "/list")
                html_snippet = i18n.translate_html(html_snippet, _lang)
        else:
            if _is_htmx:
                print("otherwise", "htmx")
                html_snippet = ""
                self.send_response(404)
            else:
                print("otherwise", "page")
                if re.search(r"""\.html?$""", _split_path[-1].lower()):
                    self.path = "/individuals.html"
                super().do_GET()
                return
        content = html_snippet.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)
        
    def end_headers(self):
        # 强制针对 HTML、JSON、YAML 等文本资源添加 UTF-8 字符集，防止前端乱码
        if self.path.endswith((".html", ".json", ".yaml", ".yml", ".js", ".css")):
            self.send_header("Content-Type", f"{self.guess_type(self.path)}; charset=utf-8")
        # 允许跨域请求（方便后续前端跨域测试 API 或拉取 openManul 数据）
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Connection", "close")
        super().end_headers()


def run_server():
    # 确保运行工作目录为当前脚本所在目录
    base_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(base_dir+"/../../template")

    server_address = (HOST, PORT)
    httpd = HTTPServer(server_address, OpenManulHTTPRequestHandler)
    
        
    global om_serv_dir
    om_serv_dir = os.path.abspath(os.path.join(base_dir, "../.."))
    global om_data_dir
    om_data_dir = os.path.abspath(os.path.join(base_dir, "../../../openManul"))
    
    global om_database
    om_database = datServ.OpenManulDataService(om_data_dir)
    
    global om_page_template
    tpl_path = "/".join([om_serv_dir, "template", "template.html"])
    with open(tpl_path, "r", encoding="utf8") as f:
        om_page_template = f.read()
    
    print(f"om_serv_dir: {om_serv_dir}")
    print(f"om_data_dir: {om_data_dir}")
        
    if HOST=="0.0.0.0":
        print(f" site: http://localhost:{PORT}")
    else:
        print(f" site: http://{HOST}:{PORT}")
    print(f" path: {base_dir}")
    print("press Ctrl+C to stop server...\n")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nserver shutdown...")
        httpd.server_close()
        sys.exit(0)


if __name__ == "__main__":
    run_server()
