function nav_toggle(sender){
    sender.classList.toggle('active')
}
function nav_selectAll(sender, event){
    event.preventDefault();
    event.stopPropagation();
    const details = sender.closest('details');
    const items = details.querySelectorAll('li a');
    for(const a of items){
        a.classList.add('active');
    }
}
function nav_deselectAll(sender, event){
    event.preventDefault();
    event.stopPropagation();
    const details = sender.closest('details');
    const items = details.querySelectorAll('li a');
    for(const a of items){
        a.classList.remove('active');
    }
}

function nav_zoo_toggled(sender){
    nav_toggle(sender);
    const details = sender.closest('ul.zoo-filter');
    const items = details.querySelectorAll('li a');
    selected_zoos = [];
    for(const a of items){
        if(a.classList.contains('active')){
            selected_zoos.push(a.name);
        }
    }
    let sections_dom = document.querySelector('sections');
    let sections = document.querySelectorAll('section');
    let segments = [];
    for(let section of sections){
        let intersection = [...section.classList].filter(x=>[...selected_zoos].includes(x));
        if(intersection.length>0 || selected_zoos.length==0){
            section.style.display = "";
            segments = segments.concat([...section.querySelectorAll('div.timeline-segment')]);
        }else{
            section.style.display = "none";
            sections_dom.appendChild(section);
            // Note: If the given child is a reference to an existing node in the document, appendChild() moves it from its current position to the new position.
        }
    }
    if(segments.length>0){
        const left = Math.min(...segments.flatMap(x=>x.style.getPropertyValue('--l')));
        const right = Math.max(...segments.flatMap(x=>x.style.getPropertyValue('--r')));
        sections_dom.style.setProperty('--min', left/1.0);
        sections_dom.style.setProperty('--max', right/1.0);
    }
}

function treeview_zoom(sender, factor){
    const treeview = sender.closest('article').querySelector('.treeview');
    let scale = treeview.style.getPropertyValue('--scale');
    if (!scale) scale = 1.0;
    scale *= factor;
    treeview.style.setProperty('font-size', `${scale}em`);
    treeview.style.setProperty('--scale', scale);
}
function treeview_zoomTo(sender, factor){
    const treeview = sender.closest('article').querySelector('.treeview');
    treeview.style.setProperty('font-size', `${factor}em`);
    treeview.style.setProperty('--scale', factor);
}

function treeview_scrollInto(manul_id){
    const title = document.querySelector('.info-title');
    const tree_card = document.querySelector(`.treeview a.bm[name="${manul_id}"]`);
    tree_card?.scrollIntoView() || title?.scrollIntoView();
}

function timeline_zoom(sender, factor){
    const timeline = sender.closest('article').querySelector('sections.timeline');
    let min = timeline.style.getPropertyValue('--min') * 1.0;
    let max = timeline.style.getPropertyValue('--max') * 1.0;
    let origin_min = timeline.style.getPropertyValue('--omin');
    let origin_max = timeline.style.getPropertyValue('--omax');
    if (!origin_min) origin_min = min;
    if (!origin_max) origin_max = max;
    const midst = (max + min) / 2.0;
    const range = (max - min) / 2.0;
    min = midst - range*factor;
    max = midst + range*factor;
    timeline.style.setProperty('--min', min);
    timeline.style.setProperty('--max', max);
    timeline.style.setProperty('--omin', origin_min);
    timeline.style.setProperty('--omax', origin_max);
}

function timeline_pan(sender, step){
    const timeline = sender.closest('article').querySelector('sections.timeline');
    let min = timeline.style.getPropertyValue('--min') * 1.0;
    let max = timeline.style.getPropertyValue('--max') * 1.0;
    let origin_min = timeline.style.getPropertyValue('--omin');
    let origin_max = timeline.style.getPropertyValue('--omax');
    if (!origin_min) origin_min = min;
    if (!origin_max) origin_max = max;
    const range = max - min;
    min = min + range*step;
    max = max + range*step;
    timeline.style.setProperty('--min', min);
    timeline.style.setProperty('--max', max);
    timeline.style.setProperty('--omin', origin_min);
    timeline.style.setProperty('--omax', origin_max);
}

function switch_lang(lang) {
    let split_path = window.location.pathname.split("/");
    split_path[1] = lang
    window.location.replace(split_path.join("/"));
}

document.addEventListener('click', function(event){
    const options = document.querySelectorAll('header nav li.nav-dropdown details[open]');
    for(const opt of options){
        if (!opt.contains(event.target)) {
            opt.removeAttribute('open');
        }
    }
    const references = document.querySelectorAll('omr');
    for(omr of references){
        if (omr.contains(event.target)) {
            const ref_id   = omr.innerHTML;
            const manul_id = omr.closest('a.bm').name;
            window.location.href = `/reference/manul/${manul_id}/${ref_id}`;
        }
    }
});
