function run_globe() {
    'use strict';
    if (typeof h3 === 'undefined') { alert('h3-js 未加载'); return; }
    var canvas = document.getElementById('globe');

    // ==========================================
    // 1. 实际数据加载 & 模拟后端
    // ==========================================
    // 从服务端 /data/zoos 获取：[['Xi-Ning', 36.6276, 101.736], ...]
    // 先声明空数组，等数据加载后再填充
    var zoos = [];

    // 异步加载实际数据，完成后初始化标注点
    async function loadZooData() {
        try {
            var response = await fetch('/data/zoos');
            if (!response.ok) throw new Error('HTTP ' + response.status);
            var rawData = await response.json();
            // 将 [ID, lat, lng] 格式转为对象
            zoos = rawData.map(function(row) {
                return {
                    ID: row[0],
                    lat: row[1],
                    lng: row[2]
                    // name 和 zoo_site 由服务端详情接口提供
                };
            });
        } catch (err) {
            console.error('加载动物园数据失败:', err);
            zoos = [];
        }
    }

    var gl = canvas.getContext('webgl', { antialias: true, alpha: false });
    if (!gl) return;

    var rotX = 1.2, rotY = -1.5, scale = 1.0;
    var isDragging = false, lastX = 0, lastY = 0;

    var program, aPos, aNormal, aColor;
    var uProj, uView, uLightDir;
    var posBuf, nrmBuf, colorBuf, idxBuf;
    var totalIndices = 0;

    // --- 着色器 ---
    var vsSource = [
        'attribute vec3 aPos;',
        'attribute vec3 aNormal;',
        'attribute vec3 aColor;',
        'uniform mat4 uProj;',
        'uniform mat4 uView;',
        'varying vec3 vNormal;',
        'varying vec3 vColor;',
        'void main() {',
        '  gl_Position = uProj * uView * vec4(aPos, 1.0);',
        '  vNormal = normalize((uView * vec4(aNormal, 0.0)).xyz);',
        '  vColor = aColor;',
        '}'
    ].join('\n');

    var fsSource = [
        'precision mediump float;',
        'varying vec3 vNormal;',
        'varying vec3 vColor;',
        'uniform vec3 uLightDir;',
        'void main() {',
        //'  float ndotl = max(0.0, dot(vNormal, uLightDir));',
        //'  float shade = 0.5 + 0.5 * ndotl;',
        //'  gl_FragColor = vec4(vColor * shade, 1.0);',
        'gl_FragColor = vec4(vColor, 1.0);',
        '}'
    ].join('\n');

    function compile(type, src) {
        var s = gl.createShader(type);
        gl.shaderSource(s, src);
        gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { console.error(gl.getShaderInfoLog(s)); return null; }
        return s;
    }

    function initGL() {
        program = gl.createProgram();
        gl.attachShader(program, compile(gl.VERTEX_SHADER, vsSource));
        gl.attachShader(program, compile(gl.FRAGMENT_SHADER, fsSource));
        gl.linkProgram(program);
        gl.useProgram(program);

        aPos = gl.getAttribLocation(program, 'aPos');
        aNormal = gl.getAttribLocation(program, 'aNormal');
        aColor = gl.getAttribLocation(program, 'aColor');
        uProj = gl.getUniformLocation(program, 'uProj');
        uView = gl.getUniformLocation(program, 'uView');
        uLightDir = gl.getUniformLocation(program, 'uLightDir');

        gl.uniform3f(uLightDir, -0.5, 0.8, 0.6);
        gl.enable(gl.DEPTH_TEST);
        gl.depthFunc(gl.LESS);
        gl.clearColor(0.96, 0.95, 0.92, 1.0);

        posBuf = gl.createBuffer();
        nrmBuf = gl.createBuffer();
        colorBuf = gl.createBuffer();
        idxBuf = gl.createBuffer();

        gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
        gl.enableVertexAttribArray(aPos);
        gl.vertexAttribPointer(aPos, 3, gl.FLOAT, false, 0, 0);

        gl.bindBuffer(gl.ARRAY_BUFFER, nrmBuf);
        gl.enableVertexAttribArray(aNormal);
        gl.vertexAttribPointer(aNormal, 3, gl.FLOAT, false, 0, 0);

        gl.bindBuffer(gl.ARRAY_BUFFER, colorBuf);
        gl.enableVertexAttribArray(aColor);
        gl.vertexAttribPointer(aColor, 3, gl.FLOAT, false, 0, 0);
    }

    // --- 矩阵 ---
    function getPerspectiveMatrix(fov, aspect, near, far) {
        var f = 1.0 / Math.tan(fov / 2);
        var nf = 1 / (near - far);
        return new Float32Array([
            f / aspect, 0, 0, 0,
            0, f, 0, 0,
            0, 0, (far + near) * nf, -1,
            0, 0, 2 * far * near * nf, 0
        ]);
    }

    function getViewMatrix(rx, ry, distance) {
        var cx = Math.cos(rx), sx = Math.sin(rx);
        var cy = Math.cos(ry), sy = Math.sin(ry);
        return new Float32Array([
            cy,      sx*sy,  -cx*sy,  0,
            0,       cx,      sx,     0,
            sy,     -sx*cy,   cx*cy,  0,
            0,       0,      -distance, 1
        ]);
    }

    var cssW, cssH;
    function resize() {
        let article = document.querySelector('article');
        let dpr = Math.min(window.devicePixelRatio || 1, 2);
        cssW = article.clientWidth;
        cssH = article.clientHeight;
        canvas.width = cssW * dpr;
        canvas.height = cssH * dpr;
        canvas.style.width = cssW + 'px';
        canvas.style.height = cssH + 'px';
        gl.viewport(0, 0, canvas.width, canvas.height);
    }
    window.addEventListener('resize', resize);

    function draw() {
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
        if (totalIndices === 0) return;

        var distance = 3.0 / scale; 
        var proj = getPerspectiveMatrix(Math.PI / 4, cssW / cssH, 0.1, 100.0);
        var view = getViewMatrix(rotX, rotY, distance);

        gl.uniformMatrix4fv(uProj, false, proj);
        gl.uniformMatrix4fv(uView, false, view);
        gl.drawElements(gl.TRIANGLES, totalIndices, gl.UNSIGNED_SHORT, 0);
    }

    function animate() {
        draw();
        updateMarkers(); // 每帧同步标注位置
        requestAnimationFrame(animate);
    }

    var popup_container = document.querySelector('#popup-container');
    // --- 交互 (重新校准拖拽方向) ---
    canvas.style.touchAction = 'none';   // 关键：阻止浏览器把触摸当成滚动/缩放
    canvas.addEventListener('pointerdown', function (e) {
        if (e.button !== 0 && e.pointerType === 'mouse') return; // 只响应左键
        isDragging = true;
        lastX = e.clientX;
        lastY = e.clientY;
        canvas.style.cursor = 'grabbing';
        canvas.setPointerCapture(e.pointerId);   // 捕获指针，拖出 canvas 也能继续收到事件
    });

    canvas.addEventListener('pointermove', function (e) {
        if (!isDragging) return;
        popup_container.innerHTML = "";

        var dx = e.clientX - lastX, dy = e.clientY - lastY;
        lastX = e.clientX; lastY = e.clientY;

        rotY += dx * 0.0015 * (3.0 - scale);
        rotX += dy * 0.0015 * (3.0 - scale);

        rotX = Math.max(-Math.PI / 2 + 0.05, Math.min(Math.PI / 2 - 0.05, rotX));
    });

    canvas.addEventListener('pointerup', function () {
        isDragging = false;
        canvas.style.cursor = 'grab';
    });

    canvas.addEventListener('pointercancel', function () {
        isDragging = false;
        canvas.style.cursor = 'grab';
    });
    
    var pinchStartDist = 0, pinchStartScale = 1;

    canvas.addEventListener('touchstart', function (e) {
        if (e.touches.length === 2) {
            isDragging = false;   // 双指时停止旋转
            pinchStartDist = Math.hypot(
                e.touches[0].clientX - e.touches[1].clientX,
                e.touches[0].clientY - e.touches[1].clientY
            );
            pinchStartScale = scale;
            e.preventDefault();
        }
    }, { passive: false });

    canvas.addEventListener('touchmove', function (e) {
        if (e.touches.length === 2) {
            e.preventDefault();
            var dist = Math.hypot(
                e.touches[0].clientX - e.touches[1].clientX,
                e.touches[0].clientY - e.touches[1].clientY
            );
            scale = pinchStartScale * (dist / pinchStartDist);
            scale = Math.max(0.5, Math.min(2.7, scale));
            marker_container.setAttribute("labelled", scale > 1.5);
        }
    }, { passive: false });
    
    var marker_container = document.querySelector('div#markers-container');
    function handleWheel(e) {
        e.preventDefault();
        scale *= e.deltaY > 0 ? 0.9 : 1.1;
        scale = Math.max(0.5, Math.min(2.7, scale));
        marker_container.setAttribute("labelled", scale>1.5);
    }
    canvas.addEventListener('wheel', handleWheel, { passive: false });
    marker_container.addEventListener('wheel', handleWheel, { passive: false });
  
    // ==========================================
    // 2. 标注点渲染逻辑
    // ==========================================
    var markerContainer = document.getElementById('markers-container');
    var markerElements = [];

    // 从 DOM 读取 htmx 渲染好的 .marker，计算 pos3D 并注册到 markerElements
    function initMarkers() {
        markerElements = [];
        var els = markerContainer.querySelectorAll('.marker');
        els.forEach(function(el) {
            var lat = parseFloat(el.getAttribute('lat'));
            var lng = parseFloat(el.getAttribute('lng'));
            if (isNaN(lat) || isNaN(lng)) return;

            var la = lat * Math.PI / 180;
            var lo = lng * Math.PI / 180;
            var cl = Math.cos(la);
            var pos3D = {
                x: cl * Math.sin(lo),
                y: Math.sin(la),
                z: cl * Math.cos(lo)
            };
            el.classList.add('hidden'); // 初始隐藏，等 updateMarkers 判断正背面
            markerElements.push({ el: el, pos3D: pos3D });
        });
        htmx.process(markerContainer); // 激活 htmx 插入的按钮属性
    }
  
    function updateMarkers() {
        var cx = Math.cos(rotX), sx = Math.sin(rotX);
        var cy = Math.cos(rotY), sy = Math.sin(rotY);
        var distance = 3.0 / scale;
        markerElements.forEach(function(item) {
            var p = item.pos3D;

            // 1. 计算点在相机坐标系下的位置
            var x1 = p.x * cy + p.z * sy;
            var z1 = -p.x * sy + p.z * cy;
            var y1 = p.y;
            var x2 = x1;
            var y2 = y1 * cx - z1 * sx;
            var z2 = y1 * sx + z1 * cx; 

            // 2. 背面剔除：如果点在球体背面，则隐藏
            if (z2 < -0.1) {
                item.el.classList.add('hidden');
                return;
            } else {
                item.el.classList.remove('hidden');
            }

            // 3. 透视投影计算屏幕坐标
            var cameraZ = distance - z2; 
            var f = 1.0 / Math.tan(Math.PI / 8); // 对应 FOV=45度
            var screenX = (x2 * f / (cssW / cssH) / cameraZ) * (cssW / 2) + (cssW / 2);
            var screenY = (-y2 * f / cameraZ) * (cssH / 2) + (cssH / 2);

            // 4. 应用位置，并根据缩放调整大小
            item.el.style.left = screenX + 'px';
            item.el.style.top = screenY + 'px';
            var scaleSize = Math.max(0.6, Math.min(1.5, scale * 0.8));
            item.el.style.transform = 'translate(-50%, -100%) scale(' + scaleSize + ')';
        });
    }
  
    // =====================================================================
    // --- 核心数据加载与坐标转换修正 ---
    // =====================================================================
  
    async function loadExternalData() {

        try {
            var response = await fetch('/resource/h3_l2.json');
            if (!response.ok) throw new Error('HTTP ' + response.status);

            var jsonData = await response.json();
            var positions = [];
            var normals = [];
            var colors = [];
            var indices = [];
            var vertexOffset = 0;
            var renderCount = 0;
      
            let palette = {};
            for (const p of jsonData.palette) {
                palette[p.id] = p.color;
            }
            let items = jsonData.h3;

            for (const item of items) {
                var cellId = item[0].padEnd(15,"f");
                var color = palette[item[1]] || [0.5, 0.5, 0.5];

                // 修复：H3 地图通常将经度向右递增作为 X 轴正向。
                // 但 WebGL 默认 X 轴向右，如果我们使用 sin(lng)，东经会跑到左边。
                // 这里把 Z 轴改为 cos(lng)，X 轴改为 sin(lng)，确保东半球在右边。
                var boundary = h3.cellToBoundary(cellId);
                if (!boundary || boundary.length < 3) continue;

                var verts = [];
                for (var k = 0; k < boundary.length; k++) {
                    var la = boundary[k][0] * Math.PI / 180;
                    var lo = boundary[k][1] * Math.PI / 180;
                    var cl = Math.cos(la);
                    // 核心修正：X = cos(lat)*sin(lng), Z = cos(lat)*cos(lng)
                    // 这样就能确保东经90度在右边，西经90度在左边
                    verts.push([cl * Math.sin(lo), Math.sin(la), cl * Math.cos(lo)]);
                }

                var cx = 0, cy = 0, cz = 0;
                for (var m = 0; m < verts.length; m++) {
                    cx += verts[m][0]; cy += verts[m][1]; cz += verts[m][2];
                }
                var len = Math.hypot(cx, cy, cz);
                var center = [cx / len, cy / len, cz / len];

                // 写入中心点
                positions.push(center[0], center[1], center[2]);
                normals.push(center[0], center[1], center[2]);
                colors.push(color[0], color[1], color[2]);

                // 写入边界点
                for (var n = 0; n < verts.length; n++) {
                    positions.push(verts[n][0], verts[n][1], verts[n][2]);
                    normals.push(center[0], center[1], center[2]);
                    colors.push(color[0], color[1], color[2]);
                }

                // 写入索引
                var cnt = verts.length;
                for (var q = 0; q < cnt; q++) {
                    indices.push(vertexOffset);
                    indices.push(vertexOffset + 1 + q);
                    indices.push(vertexOffset + 1 + ((q + 1) % cnt));
                }
                vertexOffset += cnt + 1;
                renderCount++;
            }

            // 上传到 GPU
            gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
            gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(positions), gl.STATIC_DRAW);

            gl.bindBuffer(gl.ARRAY_BUFFER, nrmBuf);
            gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(normals), gl.STATIC_DRAW);

            gl.bindBuffer(gl.ARRAY_BUFFER, colorBuf);
            gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(colors), gl.STATIC_DRAW);

            gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, idxBuf);
            gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(indices), gl.STATIC_DRAW);

            totalIndices = indices.length;

    } catch (err) {
            console.error(err);
        }
    }

    // --- 启动 ---
    initGL();
    resize();
    loadExternalData();
    // htmx 把 /{lang}/globe/markers 内容换进 #markers-container 后，再初始化
    markerContainer.addEventListener('htmx:afterSwap', function(evt) {
        if (evt.detail.target === markerContainer) {
            initMarkers();
        }
    });
    animate();
}
