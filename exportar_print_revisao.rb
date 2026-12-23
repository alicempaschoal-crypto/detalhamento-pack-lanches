# PAC Lanches · exporta as cenas de perspectiva, uma por uma, do jeito que estão
# (estilo, sombras, neblina, seção e tags de cada cena) para a pasta "Print Revisão",
# ao lado do arquivo .skp.
# Uso: com o modelo aberto, Janelas > Console Ruby e cole:
#   load 'C:/caminho/exportar_print_revisao.rb'

LARGURA = 3840        # px; a altura segue a proporção da janela de cada cena
ANTIALIAS = true

model = Sketchup.active_model
view  = model.active_view
pasta = File.join(File.dirname(model.path), 'Print Revisão')
Dir.mkdir(pasta) unless File.directory?(pasta)

# só perspectivas (cenas de planta/ortogonais ficam de fora)
cenas = model.pages.to_a.select { |p| p.camera && p.camera.perspective? }

trans_antiga = model.options['PageOptions']['ShowTransition']
model.options['PageOptions']['ShowTransition'] = false

cenas.each_with_index do |cena, i|
  model.pages.selected_page = cena
  view.refresh
  altura = (LARGURA * view.vpheight.to_f / view.vpwidth).round
  nome = format('%02d_%s.png', i + 1, cena.name.gsub(/[\\\/:*?"<>|]/, '_'))
  ok = view.write_image(
    filename: File.join(pasta, nome),
    width: LARGURA, height: altura,
    antialias: ANTIALIAS, transparent: false
  )
  puts "#{ok ? 'ok ' : 'ERRO'} #{nome}"
end

model.options['PageOptions']['ShowTransition'] = trans_antiga
puts "Pronto: #{cenas.size} cenas em #{pasta}"
