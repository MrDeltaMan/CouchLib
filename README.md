# 🛋️ CouchLib: Gerenciador de Bibliotecas de Vídeo Offline com Gamepad

**Descrição:** O CouchLib é um projeto de código aberto para Linux feito para gerenciar bibliotecas de vídeo locais (os legais, oficialmente). Ele foi pensado do zero para ser operado 100% com gamepads. O programa segue uma filosofia de simplicidade e conforto, sendo a ferramenta perfeita para uso em HTPCs ou simplesmente para setups que buscam baixa fricção na hora de assistir a um filme no sofá.

Nosso objetivo não é competir com ferramentas muito mais poderosas, como o Kodi ou Plex. O objetivo é dar uma solução mais simples, direto ao ponto, sem cadastros, raspagem, gerenciamento de API ou qualquer coisa mais complicada. A única coisa que o CouchLib espera de você é:

* Um caminho de pasta conhecido, que leve a uma biblioteca de vídeos;
* Um controle de videogame conectado ao seu dispositivo Linux;
* E os vídeos... obviamente você não procuraria um gerenciador de vídeos sem ter isso pelo menos.

## 📥 Como Instalar?

1. No topo deste repositório, clique no botão verde **Code** e depois em **Download ZIP**. Caso seja daltônico, o botão continua sendo o "Code" independente da cor que você esteja enxergando.

2. Extraia o arquivo baixado na sua pasta favorita e, então, abra a pasta extraída.

3. Clique com o botão direito em um espaço vazio dentro da pasta, selecione "Abrir no Terminal" (ou equivalente) e rode o seguinte comando:

   ```bash
   ./install.sh
   ```

4. Após o comando, o instalador irá detectar sua distro (espero que não seja algo obscuro, tipo a Distro do Luan Santana) e fará a instalação adequada, mas antes, caso ele peça sua senha, digite-a. Em caso de medinho, envie o `install.sh` para sua equipe de TI favorita (ou para alguma IA); ou veja você mesmo, abrindo o arquivo com qualquer programa de texto, e você poderá auditar por conta própria que não tem nada de malicioso em permitir que o seu PC o execute. Após digitar sua preciosa chave, o script irá instalar o CouchLib. Aguarde, ele fará o processo por você...

5. Tudo pronto! Digite "CouchLib" no menu de aplicativos do seu sistema e clique no ícone para iniciar. Olha que fácil!

6. Uma dica extra (opcional): o autor desse projeto também tem o Blaster, que é outro programa Linux feito para criar atalhos de desktop usando gamepads. Caso queira remover totalmente a fricção e abrir o CouchLib já pelo controle (seu preguiçoso), você pode acessar o [Blaster](https://github.com/MrDeltaMan/Blaster) e baixar o protótipo por lá. Infelizmente, só tem para `.deb`, mas o código está inteiro lá para compilar, e é Python, não deve ser difícil de fazer funcionar na sua distro que não seja Debian.

Lá, você coloca como comando:

```bash
QT_QPA_PLATFORM=xcb ~/.local/share/CouchLib/venv/bin/python3 ~/.local/share/CouchLib/src/main.py
```

E então aplique o combo que preferir no seu controle. Salve o combo, e pronto, CouchLib 100% usável pelo controle.

## 🎮 Como Usar?

O CouchLib é simples e intuitivo, pensado 100% para uso com gamepads. Então, o requisito para um uso confortável e estável é um gamepad.

1. **Primeiro Passo**: Ao entrar no CouchLib pela primeira vez, você irá se deparar com uma tela que pedirá a sua biblioteca principal. O único botão que você pode apertar é **A** (controle tipo Xbox) ou **Cruz** (controle PlayStation), ou equivalentes. Usaremos A/Cruz, B/Círculo, X/Quadrado e Y/Triângulo como padrão para cada botão nas explicações seguintes (Xbox e PlayStation, respectivamente).

2. **Seleção de Biblioteca**: Ao pressionar A/Cruz na primeira tela, você cairá em uma nova tela, um navegador de arquivos simplificado. Com o pressionar do direcional (DPAD) para cima ou para baixo, você é capaz de navegar pelas pastas. Inicialmente, seu `home/SEU_USER`. Ao pressionar A/Cruz, você abre uma pasta, mostrando as pastas dentro dela. B/Círculo retorna para a pasta anterior. E, por fim, Y/Triângulo confirma a pasta **que está aberta** como sua **biblioteca principal**. Essa vai ser a pasta que o programa sempre irá iniciar a partir do momento em que você a confirmar.

3. **A Biblioteca**: A biblioteca principal irá exibir tanto as pastas quanto os vídeos que existirem dentro dela. Por padrão, esses elementos são exibidos em grid (quadrados grandes com colunas e linhas); mas, caso você pressione X/Quadrado, você muda para o modo lista, exibindo cada elemento um em cima do outro. O mesmo botão retorna para o modo grid. Todos os elementos podem ser explorados usando o DPAD, que irá destacar o elemento com uma borda colorida. Pressionando A/Cruz, você irá abrir o elemento. Abrir pastas fará com que elas exibam seu conteúdo (e, assim, abrindo uma subbiblioteca, que também pode abrir outra subbiblioteca, e outra, e mais outra, e assim por diante...); já ao pressionar o mesmo botão em um vídeo, ele irá reproduzi-lo imediatamente em tela cheia.

4. **Pesquisar**: Acima da biblioteca, você verá uma barra de busca, que pode ser selecionada com o DPAD indo para cima. Apertando A/Cruz nela, será exibido um teclado virtual, e, com o mesmo botão, selecionando uma das teclas, você consegue digitar. Ao digitar um nome válido e então clicar em **Buscar**, ele irá exibir todas as pastas e vídeos correspondentes. Isso é útil, principalmente para bibliotecas muito grandes.

5. **Remover Biblioteca**: Caso queira alterar a biblioteca, existe um ícone bem ao lado da barra de pesquisa. Ao pressionar A/Cruz, ele irá exibir uma mensagem explicando exatamente o que aquele botão faz, com duas opções: "Sim" e "Não". Esse botão irá desvincular a sua biblioteca principal atual e retornará ao seletor de bibliotecas (o mesmo que você viu ao iniciar o programa pela primeira vez). Assim, você pode selecionar outra biblioteca da sua escolha... ou retornar à mesma biblioteca, se você for meio... estranho.

6. **Menu flutuante**: Enquanto um vídeo está sendo reproduzido, você pode apertar qualquer direção do DPAD, e isso irá acionar o **Menu Flutuante**. É através dele que você poderá manipular o vídeo ao seu gosto. Cada botão tem uma função diferente:

* **Play/Pause**: Ao apertar esse botão, o vídeo irá congelar e descongelar, permitindo aquela pausa para o xixi. Esse é alterado com A/Cruz.
* **Retroceder 10s**: Retrocede 10 segundos do vídeo, quando você perdeu alguma coisa por ter ficado distraído. O melhor amigo do TDAH. Esse é confirmado com A/Cruz.
* **Avançar 10s**: Faz o oposto do anterior, avançando 10 segundos. Esse é para quem está impaciente ou quando chega aquela cena picante que você não quer que seus pais vejam. Esse é confirmado com A/Cruz.
**Linha de Reprodução:** Acima de todos os botões, você verá uma linha que move junto com o avanço do vídeo, com um pequeno quadrado branco dividindo uma parte colorida e uma parte vazia. Usando o DPAD para cima, você consegue selecionar essa linha, e apertando o DPAD para a esquerda ou para a direita, você consegue retroceder e avançar, sem precisar dos dois botões anteriores... tadinhos :(.
* **Áudio**: Este botão serve para alterar a faixa de áudio do vídeo, que é o caso de muitos filmes que precisam atender o usuário que gosta de assistir dublado, mas que também precisa que o público da língua original (e outros) entenda o filme. Esse é alterado com A/Cruz.
* **Legenda**: O mesmo do anterior, mas para as legendas. Também é alterado com A/Cruz.
* **Volume**: Este é para diminuir aquele som de explosão estourado e aumentar o som das falas... por algum motivo, eles nunca normalizam os dois. Apertando A/Cruz, ele abre o editor de volume, e, usando o DPAD para a esquerda, ele diminui 5%; para a direita, ele aumenta 5%. Perdão aos fãs de volume em número par, pois só tem 10 opções.
* **Modos**: Esse botão alterna entre 3 modos de como o vídeo termina. O modo **One Shot** é o modo em que o vídeo termina e simplesmente fecha, retornando para a pasta. O modo **Playlist** iniciará o próximo vídeo em ordem alfabética presente na mesma pasta (ele também irá exibir um botão **Pular Para o Próximo** em cerca de 90% do tempo de reprodução que, ao ser confirmado com A/X, pula diretamente para o próximo vídeo — a menos que o Menu Flutuante esteja visível). E, por fim, o **Loop**, que, ao finalizar o vídeo, retorna para o seu início, mantendo-se assim até que o modo seja alterado. Esse é alternado com A/Cruz.
* **Sair**: E, por último, sua escotilha para quando você está de saco cheio daquele filme ou daquela série que você não faz a MENOR IDEIA do porquê está no seu computador, e assim você pode acabar com o sofrimento e ir ver algo melhor.

O menu flutuante irá sumir gradualmente após ficar sem uso, mas ele pode deixar de ser exibido com um único apertar de B/Círculo. Apertar duas vezes (ou uma vez já com o menu invisível) irá fechar o vídeo em si, tal qual o botão **Sair**.

Para sair do CouchLib em si, basta segurar o botão Y/Triângulo por 5 segundos em qualquer lugar do programa, que já irá fechar toda a interface.

Num geral, DPAD move seleções, A/Cruz confirma coisas, B/Círculo retorna coisas, Y/Triângulo faz funções secundárias, X/Quadrado alterna algumas coisas. Você acostuma conforme usa.

Ah, e um pequeno "Easter Egg"... Se você tiver uma imagem dentro de qualquer pasta da sua bíblioteca, entrar nessa pasta irá alterar o fundo do CouchLib. Isto é, você pode deixar sua coleção LITERALMENTE com a sua cara. Atenção ao nome: 'background.png'. Não vá inventar de botar 'cLeBeR_rEi_dElAs.jpg' e depois reclamar que não funcionou.

## 🤝 Como Posso Contribuir?

Caso tenha conhecimento em Python ou seja só um curioso, o projeto está totalmente aberto para ser editado e melhorado. Após a instalação, os arquivos-fonte ficam disponíveis na sua máquina no caminho:

```text
~/.local/share/CouchLib/src
```

Lá você terá acesso aos arquivos `.py` que compõem o programa de fato e poderá testar suas alterações em tempo real.

Sinta-se livre para criar forks, experimentar ideias novas ou enviar um Pull Request (PR) aqui neste repositório tão lindo. Toda contribuição é muito bem-vinda, e o CouchLib é mais uma ideia livre, uma sugestão em forma de código, para qualquer um aderir e modificar por conta própria.

Agradeço desde já pela atenção e faça um bom uso do CouchLib! 🍿
(Ou seja, não use ele para ver filme pirata, faça escondido pelo menos).
