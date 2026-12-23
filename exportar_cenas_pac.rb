# =============================================================================
#  PAC LANCHES - Exportar cenas + dados da planta  (Habitat Arquitetura)
#
#  COMO USAR (1 minuto):
#   1. Abra "pac nova opção final detalhamento.skp" no SketchUp.
#   2. Rode o plugin de detalhamento e crie/atualize as cenas, como de costume.
#   3. Janelas > Console Ruby. Digite (ajuste o caminho deste arquivo):
#        load 'G:/Outros computadores/Meu computador/CLIENTES 2026/PAC Lanches/exportar_cenas_pac.rb'
#   4. Espere a mensagem "PRONTO". Nada no modelo é alterado.
#
#  RESULTADO, na mesma pasta do .skp:
#   prints/NN_nome-da-cena.png      uma imagem por cena, na ordem das abas
#   prints/00_planta_terreo.png      planta vista de cima, cortada a 1,20 m
#   prints/00_planta_mezanino.png    planta do mezanino, cortada acima do piso dele
#   prints/pac_cenas.json            câmera de cada cena, posição dos móveis e
#                                    a escala das plantas (para a planta interativa)
# =============================================================================
require 'json'

module PacExport
  LARGURA = 3200          # px das imagens das cenas
  ALTURA  = 1800
  PLANTA_PX = 3000        # px do lado maior das plantas
  CORTE_TERREO_M = 1.20   # altura do corte da planta do térreo
  MEZANINO_PISO_M = nil   # nil = detecta sozinho; ou informe ex.: 2.95
  PROFUNDIDADE_MAX = 4    # quantos níveis de grupos/componentes listar

  def self.slug(s)
    t = s.to_s.unicode_normalize(:nfkd).encode('ASCII', invalid: :replace, undef: :replace, replace: '')
    t = t.downcase.gsub(/[^a-z0-9]+/, '-').gsub(/^-|-$/, '')
    t.empty? ? 'cena' : t
  end

  def self.pt(p)  [p.x.to_m.round(3), p.y.to_m.round(3), p.z.to_m.round(3)] end

  def self.cam_info(c)
    {
      eye: pt(c.eye), target: pt(c.target), up: [c.up.x.round(4), c.up.y.round(4), c.up.z.round(4)],
      perspective: c.perspective?,
      fov: (c.perspective? ? c.fov.round(2) : nil),
      ortho_height_m: (c.perspective? ? nil : c.height.to_m.round(3))
    }
  end

  def self.listar(ents, tr, nivel, caminho, saida)
    return if nivel > PROFUNDIDADE_MAX
    ents.each do |e|
      next unless e.is_a?(Sketchup::Group) || e.is_a?(Sketchup::ComponentInstance)
      d = e.definition
      nome = e.name.to_s.empty? ? d.name.to_s : e.name.to_s
      t = tr * e.transformation
      bb = Geom::BoundingBox.new
      d.bounds.tap { |b| 8.times { |i| bb.add(b.corner(i).transform(t)) } }
      saida << {
        nome: nome, definicao: d.name.to_s, tag: (e.layer ? e.layer.name : ''),
        nivel: nivel, caminho: (caminho + [nome]).join(' > '),
        visivel: e.visible?, min: pt(bb.min), max: pt(bb.max)
      }
      listar(d.entities, t, nivel + 1, caminho + [nome], saida)
    end
  end

  def self.planta(model, view, arquivo, z_corte_m)
    bb = model.bounds
    cx = (bb.min.x + bb.max.x) / 2.0
    cy = (bb.min.y + bb.max.y) / 2.0
    w = bb.width; h = bb.height
    largura_img = w >= h ? PLANTA_PX : (PLANTA_PX * w / h).round
    altura_img  = w >= h ? (PLANTA_PX * h / w).round : PLANTA_PX
    margem = 1.06
    alt_vista = [h, w * altura_img.to_f / largura_img].max * margem
    sp = model.entities.add_section_plane([Geom::Point3d.new(0, 0, z_corte_m.m), Geom::Vector3d.new(0, 0, -1)])
    sp.activate
    cam = Sketchup::Camera.new(Geom::Point3d.new(cx, cy, bb.max.z + 50.m), Geom::Point3d.new(cx, cy, 0), Geom::Vector3d.new(0, 1, 0))
    cam.perspective = false
    cam.height = alt_vista
    view.camera = cam
    view.write_image(filename: arquivo, width: largura_img, height: altura_img, antialias: true, transparent: false)
    sp.erase! if sp.valid?
    px_por_m = altura_img / alt_vista.to_m
    { arquivo: File.basename(arquivo), corte_m: z_corte_m, largura_px: largura_img, altura_px: altura_img,
      centro_m: [cx.to_m.round(3), cy.to_m.round(3)], px_por_m: px_por_m.round(4),
      nota: 'pixel_x = largura/2 + (x - centro_x)*px_por_m ; pixel_y = altura/2 - (y - centro_y)*px_por_m' }
  end

  def self.detectar_mezanino(itens)
    return MEZANINO_PISO_M if MEZANINO_PISO_M
    cand = itens.select { |i| (i[:nome] + ' ' + i[:tag]).downcase =~ /mezanin|laje/ }
    zs = cand.map { |i| i[:max][2] }.select { |z| z > 2.0 && z < 5.0 }
    zs.empty? ? 2.95 : zs.max
  end

  def self.rodar
    model = Sketchup.active_model
    if model.path.to_s.empty?
      UI.messagebox('Salve o modelo antes de exportar.'); return
    end
    pasta = File.join(File.dirname(model.path), 'prints')
    Dir.mkdir(pasta) unless File.directory?(pasta)
    view = model.active_view
    cam_original = Sketchup::Camera.new(view.camera.eye, view.camera.target, view.camera.up)
    pagina_original = model.pages.selected_page
    opts = model.options['PageOptions']
    trans = opts['ShowTransition']
    opts['ShowTransition'] = false

    cenas = []
    model.pages.each_with_index do |pg, i|
      model.pages.selected_page = pg
      view.refresh
      arq = File.join(pasta, format('%02d_%s.png', i + 1, slug(pg.name)))
      view.write_image(filename: arq, width: LARGURA, height: ALTURA, antialias: true, transparent: false)
      cenas << { ordem: i + 1, nome: pg.name, descricao: pg.description.to_s, arquivo: File.basename(arq),
                 camera: cam_info(pg.camera) }
      puts "cena #{i + 1}/#{model.pages.size}: #{pg.name}"
    end

    itens = []
    listar(model.entities, Geom::Transformation.new, 1, [], itens)
    z_mez = detectar_mezanino(itens)

    plantas = []
    model.start_operation('PAC export plantas', true)
    begin
      plantas << planta(model, view, File.join(pasta, '00_planta_terreo.png'), CORTE_TERREO_M).merge(nivel: 'terreo')
      plantas << planta(model, view, File.join(pasta, '00_planta_mezanino.png'), z_mez + 1.20).merge(nivel: 'mezanino', piso_m: z_mez)
    ensure
      model.abort_operation
    end

    bb = model.bounds
    dados = {
      projeto: 'PAC Lanches', modelo: File.basename(model.path), gerado_em: Time.now.to_s,
      limites_m: { min: pt(bb.min), max: pt(bb.max) },
      tags: model.layers.map { |l| { nome: l.name, visivel: l.visible? } },
      cenas: cenas, plantas: plantas, itens: itens
    }
    File.write(File.join(pasta, 'pac_cenas.json'), JSON.pretty_generate(dados))

    opts['ShowTransition'] = trans
    if pagina_original
      model.pages.selected_page = pagina_original
    else
      view.camera = cam_original
    end
    msg = "PRONTO: #{cenas.size} cenas + 2 plantas em\n#{pasta}"
    puts msg
    UI.messagebox(msg)
  end
end

PacExport.rodar
