# -*- coding: UTF-8 -*-
import json
import yaml
from jsonschema import validate
from . import tree

class OpenManulDataService:
    """OpenManul Data Service Class for OpenManulServer"""
    def __init__(self, path):
        self.zoos = {}
        
        filename = "/".join([path, "data", "zoo", "names.yaml"])
        schema_f = "/".join([path, "schema", "zoo", "names.schema.yaml"])
        with open(filename, encoding="utf8") as f:
            zoos = yaml.safe_load(f)
            with open(schema_f, encoding="utf8") as sf:
                schema = yaml.safe_load(sf)
                validate(instance=zoos, schema=schema)
            for zoo in zoos:
                zoo_id = zoo["ID"]
                if zoo_id in self.zoos: raise Exception(f"repeated zoo ID: {zoo_id}")
                self.zoos[zoo_id] = zoo
        
        filename = "/".join([path, "data", "zoo", "information.yaml"])
        schema_f = "/".join([path, "schema", "zoo", "information.schema.yaml"])
        with open(filename, encoding="utf8") as f:
            zoo_infos = yaml.safe_load(f)
            with open(schema_f, encoding="utf8") as sf:
                schema = yaml.safe_load(sf)
                validate(instance=zoo_infos, schema=schema)
            for zoo_info in zoo_infos:
                zoo_id = zoo_info["ID"]
                if zoo_id not in self.zoos: raise Exception(f"zoo ID not found: {zoo_id}")
                for k in zoo_info:
                    self.zoos[zoo_id][k] = zoo_info[k]
        
        self.manuls = {}
        
        filename = "/".join([path, "data", "individuals", "manul", "names.yaml"])
        schema_f = "/".join([path, "schema", "individuals", "names.schema.yaml"])
        with open(filename, encoding="utf8") as f:
            names = yaml.safe_load(f)
            with open(schema_f, encoding="utf8") as sf:
                schema = yaml.safe_load(sf)
                validate(instance=names, schema=schema)
            for name in names:
                manul_id = name["ID"]
                if manul_id in self.manuls: raise Exception(f"repeated manul ID: {manul_id}")
                self.manuls[manul_id] = name
        
        filename = "/".join([path, "data", "individuals", "manul", "information.yaml"])
        schema_f = "/".join([path, "schema", "individuals", "information.schema.yaml"])
        with open(filename, encoding="utf8") as f:
            infos = yaml.safe_load(f)
            with open(schema_f, encoding="utf8") as sf:
                schema = yaml.safe_load(sf)
                validate(instance=infos, schema=schema)
            for info in infos:
                manul_id = info["ID"]
                if manul_id not in self.manuls: raise Exception(f"manul ID not found: {manul_id}")
                for k in info:
                    self.manuls[manul_id][k] = info[k]
        
        self.image_credits = {}
        
        filename = "/".join([path, "data", "individuals", "manul", "image_credit.yaml"])
        schema_f = "/".join([path, "schema", "individuals", "image_credit.schema.yaml"])
        with open(filename, encoding="utf8") as f:
            images = yaml.safe_load(f)
            with open(schema_f, encoding="utf8") as sf:
                schema = yaml.safe_load(sf)
                validate(instance=images, schema=schema)
            for img in images:
                image_id = img["ImgID"]
                if image_id in self.image_credits: raise Exception(f"repeated image ID: {image_id}")
                manul_id = "_".join(image_id.split("_")[:-1])
                self.image_credits[image_id] = {**img, **{"ID": manul_id}}
                if manul_id in self.manuls:
                    no_image_yet = "ImgID" not in self.manuls[manul_id]
                    is_cover_img = img.get("cover", False)
                    if no_image_yet or is_cover_img:
                        self.manuls[manul_id]["ImgID"] = image_id
                        self.manuls[manul_id]["ImgAuthor"] = img.get("author","")
                        self.manuls[manul_id]["ImgLink"] = img.get("link",".")
                else:
                    raise Exception(f"image ({image_id}) belongs to unknown manul ID: {manul_id}")
        
        self.litters = {}
        
        filename = "/".join([path, "data", "individuals", "manul", "litters.yaml"])
        schema_f = "/".join([path, "schema", "individuals", "litters.schema.yaml"])
        with open(filename, encoding="utf8") as f:
            litters = yaml.safe_load(f)
            with open(schema_f, encoding="utf8") as sf:
                schema = yaml.safe_load(sf)
                validate(instance=litters, schema=schema)
            for litter in litters:
                litter_id = litter["ID"]
                mother_id = litter.get("mother")
                if mother_id and mother_id not in self.manuls: raise Exception(f"mamanul ID not found: {mother_id}")
                if "father_candidates" in litter:
                    father_ids = litter["father_candidates"]
                else:
                    father_ids = [litter.get("father")]
                for father_id in father_ids:
                    if father_id and father_id not in self.manuls: raise Exception(f"papanul ID not found: {father_id}")
                kitten_ids = litter["kittens"]
                for kitten_id in kitten_ids:
                    if kitten_id and kitten_id not in self.manuls: raise Exception(f"minul ID not found: {kitten_id}")
                if litter_id in self.litters: print(f"\n[warning] repeated litter_id: {litter_id}")
                self.litters[litter_id] = litter
        
        self.former_ids = {}
        self.former_ids_reversed = {}
        
        filename = "/".join([path, "data", "individuals", "manul", "former_id.yaml"])
        schema_f = "/".join([path, "schema", "individuals", "former_id.schema.yaml"])
        with open(filename, encoding="utf8") as f:
            aliases = yaml.safe_load(f)
            with open(schema_f, encoding="utf8") as sf:
                schema = yaml.safe_load(sf)
                validate(instance=aliases, schema=schema)
            for alias in aliases:
                former_id = alias["alias"]
                manul_id = alias["ID"]
                self.former_ids[former_id] = manul_id
                self.former_ids_reversed[manul_id] = self.former_ids_reversed.get(manul_id, []) + [former_id]

        self.former_zoo_ids = {}
        self.former_zoo_ids_reversed = {}
        
        filename = "/".join([path, "data", "zoo", "former_id.yaml"])
        schema_f = "/".join([path, "schema", "zoo", "former_id.schema.yaml"])
        with open(filename, encoding="utf8") as f:
            aliases = yaml.safe_load(f)
            with open(schema_f, encoding="utf8") as sf:
                schema = yaml.safe_load(sf)
                validate(instance=aliases, schema=schema)
            for alias in aliases:
                former_id = alias["alias"]
                manul_id = alias["ID"]
                self.former_zoo_ids[former_id] = manul_id
                self.former_zoo_ids_reversed[manul_id] = self.former_zoo_ids_reversed.get(manul_id, []) + [former_id]

    def __del__(self):
        pass

    def getIndividuals(self, filter=""):
        return self.manuls

    def getIndividualByID(self, id):
        result = self.manuls.get(id, None)
        is_redirect = False
        if not result:
            new_id = self.former_ids.get(id)
            result = self.manuls.get(new_id, None)
            if result:
                is_redirect = True
        return(result, is_redirect)

    def getIndividualsRelatedTo(self, core_id):
        parents = []
        partners = []
        children = []
        for litter in self.litters.values():
            if core_id in litter.get("kittens",[]):
                m = litter.get("mother", None)
                if m: parents.append(m)
                f = litter.get("father", None)
                if f: parents.append(f)
                parents += litter.get("father_candidates", [])
            if core_id in litter.get("mother",[]):
                children += litter.get("kittens", [])
                p = litter.get("father", None)
                if p: partners.append(p)
                partners += litter.get("father_candidates", [])
            if core_id in litter.get("father",[]):
                children += litter.get("kittens", [])
                p = litter.get("mother", None)
                if p: partners.append(p)
        related_ids = list(dict.fromkeys(parents + partners + children))
        related_rec = {x:self.manuls[x] for x in related_ids}
        return related_rec
	
    def getTreeGridByID(self, core_id):
        return(tree.family_tree_by_core(core_id, self.litters, self.manuls))
    
    def getIndividual_images(self, id):
        imgs = self.image_credits
        images = {img_id:imgs[img_id] for img_id in imgs if imgs[img_id]["ID"] == id}
        return images
        
    def getZoos(self, filter=""):
        return self.zoos
        
    def getZooByID(self, id):
        result = self.zoos.get(id, None)
        is_redirect = False
        if not result:
            new_id = self.former_zoo_ids.get(id)
            result = self.zoos.get(new_id, None)
            if result:
                is_redirect = True
        return(result, is_redirect)
