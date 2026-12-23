# PAC Lanches · EP-02 · monta o LayOut a partir do template (plano B)
# Use só se o arquivo PAC_Lanches_EP02.layout não abrir no LayOut.
# Como usar: no SketchUp, Janelas > Console Ruby, cole:  load 'C:/caminho/montar_layout_pac.rb'
# Ajuste PASTA abaixo para a pasta PAC Lanches do seu computador.

PASTA    = 'C:/Users/SEU_USUARIO/Google Drive/PAC Lanches'
TEMPLATE = File.join(PASTA, 'template', 'TEMPLATE_A4_ALICE_ARQ.layout')
SAIDA    = File.join(PASTA, 'PAC_Lanches_EP02_rb.layout')

# página do template => [imagem, nome final da página]
PRANCHAS = {
  'Planta de Demolir e Construir' => [['plantas/01_demolir_construir_terreo.png', 'Planta de Demolir e Construir — Térreo'],
                                      ['plantas/02_demolir_construir_mezanino.png', 'Planta de Demolir e Construir — Mezanino']],
  'Planta Layout Técnico'         => [['plantas/03_layout_tecnico_terreo.png', 'Planta Layout Técnico — Térreo'],
                                      ['plantas/04_layout_tecnico_mezanino.png', 'Planta Layout Técnico — Mezanino']],
  'Planta Humanizada'             => [['plantas/05_humanizada_terreo.png', 'Planta Humanizada — Térreo'],
                                      ['plantas/06_humanizada_mezanino.png', 'Planta Humanizada — Mezanino']],
  'Planta de Equipamentos'        => [['plantas/07_equipamentos_fundos.png', 'Planta de Equipamentos — Fundos e linha quente'],
                                      ['plantas/08_equipamentos_frente_quadro.png', 'Planta de Equipamentos — Frente e quadro']],
  'Perspectiva Estudo' => [['prints/01_Cena1.png',  'Perspectiva Estudo — Produção']],
  'Perspectiva 1'      => [['renders/render_fachada.jpg',  'Perspectiva 1 — Fachada']],
  'Perspectiva 2'      => [['renders/render_atendimento.jpg',  'Perspectiva 2 — Atendimento e caixa']],
  'Perspectiva 3'      => [['prints/06_Cena6.png',  'Perspectiva 3 — Embalagem e expedição']],
  'Perspectiva 4'      => [['prints/11_Cena11.png', 'Perspectiva 4 — Câmara fria']],
  'Perspectiva Corte'  => [['prints/12_Cena12.png', 'Perspectiva Corte — Produção']],
  'Isometria 1'        => [['prints/15_Cena15.png', 'Perspectiva 5 — Copa (mezanino)']],
  'Isometria 2'        => [['prints/16_Cena16.png', 'Perspectiva 6 — Estoque (mezanino)']]
}

def area_util(pagina)
  # maior viewport do SketchUp na página = onde a imagem entra
  vps = pagina.entities.grep(Layout::SketchUpModel)
  return Geom::Bounds2d.new(0.45, 0.40, 10.3, 6.55) if vps.empty?
  b = vps.max_by { |v| v.bounds.width * v.bounds.height }.bounds
  Geom::Bounds2d.new(b.upper_left.x, b.upper_left.y, b.width, b.height)
end

def encaixar(img, area)
  w, h = img.bounds.width, img.bounds.height
  k = [area.width / w, area.height / h].min
  nw, nh = w * k, h * k
  x = area.upper_left.x + (area.width - nw) / 2
  y = area.upper_left.y + (area.height - nh) / 2
  img.bounds = Geom::Bounds2d.new(x, y, nw, nh)
end

doc = Layout::Document.open(TEMPLATE)
doc.auto_text_definitions.each do |d|
  d.custom_text = 'PAC LANCHES — ESTUDO PRELIMINAR 02' if d.name == 'PROJETO'
end rescue nil

PRANCHAS.each do |nome_tpl, itens|
  base = doc.pages.find { |p| p.name == nome_tpl }
  unless base
    puts "Página não encontrada no template: #{nome_tpl}"
    next
  end
  itens.each_with_index do |(arq, nome), i|
    pagina = i.zero? ? base : doc.pages.add(nome)
    pagina.name = nome
    area = area_util(base)
    pagina.entities.grep(Layout::SketchUpModel).each { |v| doc.remove_entity(v) } if i.zero?
    caminho = File.join(PASTA, arq)
    unless File.exist?(caminho)
      puts "Imagem não encontrada: #{caminho}"
      next
    end
    img = Layout::Image.new(caminho, area)
    doc.add_entity(img, doc.layers.first, pagina)
    encaixar(img, area)
    puts "ok: #{nome}"
  end
end

doc.save(SAIDA)
puts "Salvo em #{SAIDA}"
