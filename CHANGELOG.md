# Changelog

## [0.14.0](https://github.com/mitchou10/michel/compare/v0.13.0...v0.14.0) (2026-12-26)


### Features

* keep a security log of what Michel does ([a69469d](https://github.com/mitchou10/michel/commit/a69469dd03dfaa5732f97dcb25fc4a99c961b1a3))
* log the approvals and set the log in the preferences ([77305ec](https://github.com/mitchou10/michel/commit/77305ec6fa0bdf8b45f213d34d919eb2fb883dee))
* read the security log in the app ([2edb056](https://github.com/mitchou10/michel/commit/2edb0561ac4f19b51a1f593aea4c80f471f31d4f))
* search and export the security log ([bd957dd](https://github.com/mitchou10/michel/commit/bd957dd27ff86a5e578744b4572c152d4590f706))


### Bug Fixes

* keep the secret filter fast on very long words ([43cb8f2](https://github.com/mitchou10/michel/commit/43cb8f2afd129cd795c2f404fb14bcb1a9b4a4b9))

## [0.13.0](https://github.com/mitchou10/michel/compare/v0.12.0...v0.13.0) (2026-12-26)


### Features

* read the answers aloud on macOS and Windows ([656d948](https://github.com/mitchou10/michel/commit/656d948b7b2f9cea9dd9ffc5f395df3afde18da8))
* read the answers of the bar aloud ([08a3fb4](https://github.com/mitchou10/michel/commit/08a3fb4c96ba032dbfd333f818f30892f3177619))
* turn text into speech with the machine or a service ([192e389](https://github.com/mitchou10/michel/commit/192e389a55a23de03c6ee4f810cae59378695384))


### Dependencies

* recommend the voice packages of Ubuntu ([52766fe](https://github.com/mitchou10/michel/commit/52766fe84f23fd7b9a9d2cf9ecbad657325e8ae3))

## [0.12.0](https://github.com/mitchou10/michel/compare/v0.11.0...v0.12.0) (2026-12-26)


### Features

* choose an AI or dictation provider by its name ([3bef140](https://github.com/mitchou10/michel/commit/3bef140b1731e16b1179185a7d01ca511ec21665))
* send a key only to the service it was given for ([e9c180d](https://github.com/mitchou10/michel/commit/e9c180d4c4f2373c485f21229f7b7c8d75dc1d2a))
* use the models of Anthropic ([187a646](https://github.com/mitchou10/michel/commit/187a646493d6e67a5a3879178174b5001576763c))


### Bug Fixes

* hide Groq and Google keys before sending ([2a63279](https://github.com/mitchou10/michel/commit/2a63279794a47d6880517a6bef6006528ff1ea85))
* show the reasons given by other AI services ([3ab9717](https://github.com/mitchou10/michel/commit/3ab9717e003c4f86fa6e16d759ecc881c38893b1))

## [0.11.0](https://github.com/mitchou10/michel/compare/v0.10.0...v0.11.0) (2026-12-25)


### Features

* choose and test a speech recognition service ([42a510c](https://github.com/mitchou10/michel/commit/42a510c5b1c23a8c8f7cea0e63708f89c0bcc760))
* dictate in the bar on Linux ([1feba46](https://github.com/mitchou10/michel/commit/1feba4634135390d9a29532b54cfb80ee7982d5f))
* dictate in the bar on macOS ([e5b74a3](https://github.com/mitchou10/michel/commit/e5b74a35c6d36dc9238e8d7fb5edec5b6d6cb1e4))
* dictate in the bar on Windows ([fd6c154](https://github.com/mitchou10/michel/commit/fd6c1543ba9641663870175e66f32f4244cce537))
* keep a second key in the keyring ([4a680d3](https://github.com/mitchou10/michel/commit/4a680d3aeb2437b279c110d11d5f040c549c6b19))
* open the microphone on Linux ([8097cac](https://github.com/mitchou10/michel/commit/8097cac393200f92666c493444589d4ccd738be0))


### Bug Fixes

* keep the top of the bar in place on macOS ([33175a0](https://github.com/mitchou10/michel/commit/33175a03ea9d5a94f892fa306f8a9ab7fe30bce5))


### Code Refactoring

* share the calls to a service ([99e1f9c](https://github.com/mitchou10/michel/commit/99e1f9cd429c971dbd860884a41308fc10f7d1d0))
* share the sound format between systems ([69ad5f9](https://github.com/mitchou10/michel/commit/69ad5f9afb833387af7d94bd58bef727b56e9bf3))

## [0.10.0](https://github.com/mitchou10/michel/compare/v0.9.0...v0.10.0) (2026-12-25)


### Features

* show alerts and take screenshots on macOS ([4da2318](https://github.com/mitchou10/michel/commit/4da231835e4696e87295f4ec6a4b69afdd5dfd7a))


### Bug Fixes

* open Michel again from the Dock on macOS ([6354a9a](https://github.com/mitchou10/michel/commit/6354a9a1d62465c77f72ae4b7fda3021b2352cdc))
* open only the bar after a click on an alert on macOS ([f6ed453](https://github.com/mitchou10/michel/commit/f6ed4536003daffa42b0a5fb6fd9620e017050c3))
* say when macOS refuses the alerts ([2ed6fe5](https://github.com/mitchou10/michel/commit/2ed6fe5c9f65dc16dcd2df1f6a8e310e0b2723ab))

## [0.9.0](https://github.com/mitchou10/michel/compare/v0.8.0...v0.9.0) (2026-12-25)


### Features

* build Michel for Windows ([ad96b20](https://github.com/mitchou10/michel/commit/ad96b207d975ef5fc0d167d201c1c9d7579bcebd))
* check the programs of a PowerShell command ([3d76173](https://github.com/mitchou10/michel/commit/3d7617389505a02229d20b58bf9e8bd09c679466))
* check who signed a file on Windows ([1aeff4e](https://github.com/mitchou10/michel/commit/1aeff4ee0d92b4f9527e60114caf38a7f94305b6))
* list and stop processes on Windows ([8fd523d](https://github.com/mitchou10/michel/commit/8fd523d4dede74b74617b56c3a6baa930191a4a7))
* quarantine and read files on Windows ([20dfbc6](https://github.com/mitchou10/michel/commit/20dfbc6da5de45f141607d0eae8a7b7d062f0012))
* show alerts and take screenshots on Windows ([7cf71ce](https://github.com/mitchou10/michel/commit/7cf71cecd8fc3d7e754772ccdcdb97e981f65028))
* start with the session and listen to shortcuts on Windows ([93e0ec8](https://github.com/mitchou10/michel/commit/93e0ec8754c8bfb543cc79d84c430496315dc18b))


### Bug Fixes

* read a copied image on Windows ([cc00fbe](https://github.com/mitchou10/michel/commit/cc00fbe61f9d1ab805d264151629789f58538a03))


### Code Refactoring

* let each system isolate, restore and find programs ([d93e675](https://github.com/mitchou10/michel/commit/d93e675485957a26644f92e47b1ccaf4f0da537b))
* let each system show alerts and watch copies ([f3a2ac7](https://github.com/mitchou10/michel/commit/f3a2ac7d19c1af604cf05138e61aa294dc13ab1f))

## [0.8.0](https://github.com/mitchou10/michel/compare/v0.7.0...v0.8.0) (2026-12-25)


### Features

* recognise suspicious PowerShell and cmd commands ([fc62871](https://github.com/mitchou10/michel/commit/fc62871877874182059aa94b4130385ff65140e0))


### Bug Fixes

* keep the analysis fast on crafted text ([3940883](https://github.com/mitchou10/michel/commit/394088316502f8d0ffd5e015cb40f02671a25f1a))

## [0.7.0](https://github.com/mitchou10/michel/compare/v0.6.0...v0.7.0) (2026-12-25)


### Features

* add the shortcuts from the settings ([df76656](https://github.com/mitchou10/michel/commit/df76656371e839b128377af74a736bf86c15c668))
* provide a .deb package for Ubuntu ([5b510f3](https://github.com/mitchou10/michel/commit/5b510f357878bb3193b144b4966c875f92182f04))

## [0.6.0](https://github.com/mitchou10/michel/compare/v0.5.0...v0.6.0) (2026-12-25)


### Features

* open the bar on macOS with a keyboard shortcut ([c4108ed](https://github.com/mitchou10/michel/commit/c4108ed132a924326b7523be0f4a6cef16e90b18))


### Bug Fixes

* draw the macOS windows with the renderer that works ([80df6bb](https://github.com/mitchou10/michel/commit/80df6bb5c8355ae2e763f9d23cf071a9dbe02398))


### Performance Improvements

* do not read Homebrew programs again on macOS ([7933809](https://github.com/mitchou10/michel/commit/7933809c5a24c2865aadc38b0b710732cac99ad8))

## [0.5.0](https://github.com/mitchou10/michel/compare/v0.4.0...v0.5.0) (2026-12-24)


### Features

* check commands, files and processes on macOS ([0e1bfec](https://github.com/mitchou10/michel/commit/0e1bfec865d7716a93ad0cf208de25714096dc3e))
* warn that Michel is untested outside Linux ([765ffb0](https://github.com/mitchou10/michel/commit/765ffb0a378dce4e0c2921bfd43ea0ed08a85945))


### Bug Fixes

* do not mistake user files for macOS files ([be594d6](https://github.com/mitchou10/michel/commit/be594d619274158afa7aa21cfcca23cdefc9b4e9))

## [0.4.0](https://github.com/mitchou10/michel/compare/v0.3.1...v0.4.0) (2026-12-24)


### Features

* check a screenshot with a vision model ([2b75f3d](https://github.com/mitchou10/michel/commit/2b75f3d7cc22dc6576699f93cd7e96e1ba2f7778))

## [0.3.1](https://github.com/mitchou10/michel/compare/v0.3.0...v0.3.1) (2026-12-24)


### Bug Fixes

* read files as UTF-8 and accept Windows paths ([060fa1a](https://github.com/mitchou10/michel/commit/060fa1ad78fbf20a5cb89b1c86f706b6be47e156))
* recognise secret locations in a Windows home ([fdfe457](https://github.com/mitchou10/michel/commit/fdfe457c90054f1ba9a419ccdb17f28b29745db1))


### Code Refactoring

* isolate Linux code behind a platform interface ([4bac159](https://github.com/mitchou10/michel/commit/4bac159bc6f21da6dab6a377916f42026b170953))

## [0.3.1-rc.1](https://github.com/mitchou10/michel/compare/v0.3.1-rc...v0.3.1-rc.1) (2026-12-24)


### Bug Fixes

* read files as UTF-8 and accept Windows paths ([cef9206](https://github.com/mitchou10/michel/commit/cef9206259e6440d144dd5b76e49bd0992dde4b1))
* recognise secret locations in a Windows home ([e30e0f0](https://github.com/mitchou10/michel/commit/e30e0f074df9a6fed83e6270d7f1a822ed2d917f))

## [0.3.1-rc](https://github.com/mitchou10/michel/compare/v0.3.0...v0.3.1-rc) (2026-12-24)


### Code Refactoring

* isolate Linux code behind a platform interface ([6f5ecec](https://github.com/mitchou10/michel/commit/6f5ecec4282002afdf5fd2a3ea19492ea5644199))

## [0.3.0](https://github.com/mitchou10/michel/compare/v0.2.0...v0.3.0) (2026-12-24)


### Features

* choose the icon of Michel in the settings ([9901600](https://github.com/mitchou10/michel/commit/990160086a5dae506d00020d993ce90fc9a0d311)), closes [#22](https://github.com/mitchou10/michel/issues/22)

## [0.3.0-rc](https://github.com/mitchou10/michel/compare/v0.2.0...v0.3.0-rc) (2026-12-24)


### Features

* choose the icon of Michel in the settings ([ef527d0](https://github.com/mitchou10/michel/commit/ef527d09a3c17d449d08d2726e10440cdc0f3a6c)), closes [#22](https://github.com/mitchou10/michel/issues/22)

## [0.2.0](https://github.com/mitchou10/michel/compare/v0.1.0...v0.2.0) (2026-12-24)


### Features

* add a lightweight assistant bar ([fa89887](https://github.com/mitchou10/michel/commit/fa898879deac86155749dfcdc860637942604e4a))
* add a processes tab ([5110415](https://github.com/mitchou10/michel/commit/5110415e0c4f33ea298a5c3d86799ade3c890266))
* add actions behind explicit user consent ([125cf3b](https://github.com/mitchou10/michel/commit/125cf3b77be81eab72b2dc2170d2ba92ff82f1a9))
* add local trust analysis ([a63ce28](https://github.com/mitchou10/michel/commit/a63ce28b491b496757a4e9dffd6e8ca5425f6f96))
* add phrase understanding and login setup ([6dfb509](https://github.com/mitchou10/michel/commit/6dfb509382da47d229225052ae414703a43989d7))
* add settings and close buttons to the bar ([2140218](https://github.com/mitchou10/michel/commit/214021833fb92de58a81effda549b4946d731c34))
* add settings and optional AI opinion ([42e997e](https://github.com/mitchou10/michel/commit/42e997ed062070cf7233d295eb9aba51e959fe68))
* add slash commands to the bar ([3388c6b](https://github.com/mitchou10/michel/commit/3388c6b207309158ea1ca38f1fd0856208593b03))
* add terminal and notification rendering ([ef80278](https://github.com/mitchou10/michel/commit/ef80278be1ec324c20cea9020ccf7c9fc35848ba))
* add the GTK desktop window ([2faf788](https://github.com/mitchou10/michel/commit/2faf788d6f8a6e969c9327931a98b7e3a7cf68a4))
* alert when a download looks suspicious ([b0584dd](https://github.com/mitchou10/michel/commit/b0584dd4d3268c24d1e709917f76da563c07a354))
* alert when a process looks suspicious ([c811b9e](https://github.com/mitchou10/michel/commit/c811b9edb6d206a70452ae5a53a29e177f29c575))
* always show the AI score after an analysis ([951d741](https://github.com/mitchou10/michel/commit/951d7416a1ba4e69a927b472db61fec811e7d138))
* ask for the AI address and key when none is set ([ef5ded8](https://github.com/mitchou10/michel/commit/ef5ded8b79461c350765f965d56c4a4177411e21))
* ask the AI about any item, with consent ([e90d62c](https://github.com/mitchou10/michel/commit/e90d62cfb051fd34c6a4f55ef693663f01741254))
* chart daily usage and estimate its cost ([2457cc6](https://github.com/mitchou10/michel/commit/2457cc669522a891ea859e20dc2605fc07ec7eea))
* check the origin of running processes ([7aa8131](https://github.com/mitchou10/michel/commit/7aa8131cfb1716ecec4f51e855be25428fbdb148))
* check what is copied, by notification or shortcut ([03cd977](https://github.com/mitchou10/michel/commit/03cd9772c04d5c8ad2007834e82c826ea217fa09))
* check where programs come from ([2a6cd53](https://github.com/mitchou10/michel/commit/2a6cd5346d46f5e35698f6803b748ff2b3126982))
* choose the model from the service's list ([5f4935d](https://github.com/mitchou10/michel/commit/5f4935d2280c3f77ebeb27cd4fc6ab365a3c081e))
* group the bar options in a labelled menu ([1a8966b](https://github.com/mitchou10/michel/commit/1a8966b5339d86e572574a93aa1d3d0c24e7fb96))
* hold saved conversations in the bar ([c844265](https://github.com/mitchou10/michel/commit/c844265e0295a00837f5cd0eaf80031e8fc06203))
* let the AI investigate by reading files, with consent ([21daa7c](https://github.com/mitchou10/michel/commit/21daa7c44490c4076a30d9170f396569d425abef))
* let the AI propose a command and analyse its result ([07da95f](https://github.com/mitchou10/michel/commit/07da95f5e4990f679ff58d05a019856758ca7e2f))
* let the user choose the language ([a6ec4d7](https://github.com/mitchou10/michel/commit/a6ec4d7cf788909f0c2c1958663b03beecd5786a))
* look at the network, autostart and parent of processes ([6e759f4](https://github.com/mitchou10/michel/commit/6e759f4377ee7c766671c7335ba922e4cd98d5bc))
* look inside archives and packages ([72a8e57](https://github.com/mitchou10/michel/commit/72a8e5764e3cf6f4dcc7590240dd0d41030429cb))
* open checks and processes from the bar ([f7851a2](https://github.com/mitchou10/michel/commit/f7851a28ba816063094b80912cecf2f044cdb992))
* score running processes and stop them with consent ([9e927ef](https://github.com/mitchou10/michel/commit/9e927efdc99f2574a1408d49d8bd1e97eef925a0))
* show scores as badges and discuss any analysis ([05bdf5d](https://github.com/mitchou10/michel/commit/05bdf5d6d9525319debfa51f23b59d16db9766ba))
* show the latest message first in the bar ([59c335f](https://github.com/mitchou10/michel/commit/59c335fbf103f9d9397aac09fb06912c99c3ed8f))
* show the model, tokens and cost of each AI message ([02d838e](https://github.com/mitchou10/michel/commit/02d838e06a6ad3acc4b624487df359a20553af6e))
* show the site a file was downloaded from ([f2b85d4](https://github.com/mitchou10/michel/commit/f2b85d41c1ff7776a741e84298357fffa7939195))
* show the version in the menu and settings ([fd01d2a](https://github.com/mitchou10/michel/commit/fd01d2ac4a4c0feb81d1c7141f7e052b8c42d68b))
* show token usage and add a way back to the bar ([4b7db32](https://github.com/mitchou10/michel/commit/4b7db32e6177d0ae6e367d0c1408504acc62f24a))
* stream the AI answers in the bar ([34839ba](https://github.com/mitchou10/michel/commit/34839bae573fa177b0db1984c39ba4a794a54a6c))
* timestamp the messages of a conversation ([956b309](https://github.com/mitchou10/michel/commit/956b30921ebbe9110f40f89760bdc510a1a23d06))


### Bug Fixes

* keep the bar open when switching to another app ([25d56d9](https://github.com/mitchou10/michel/commit/25d56d9d5a1c91f969e3a86391cb1ad42580145d))
* make unknown items easier to tell apart ([a868399](https://github.com/mitchou10/michel/commit/a8683998928e7fc4130a646598a062cd1a673cd0))
* trust compiled programs that match their package ([c08df48](https://github.com/mitchou10/michel/commit/c08df48868b860c394a207a369102aeea3cb4d66))


### Code Refactoring

* make the code pass type and dead code checks ([90750f4](https://github.com/mitchou10/michel/commit/90750f44a63d3d5c9e88ad46b1dbcdfa4907602e))
* remove the Mattermost bot ([46c117f](https://github.com/mitchou10/michel/commit/46c117f2aa29435b725a6027cf1e31594c605380))


### Dependencies

* add a script to regenerate screenshots ([60db8c7](https://github.com/mitchou10/michel/commit/60db8c757c3ddd3878221ca5295400556cf44f50))
* check every commit with pre-commit ([b9c6cd3](https://github.com/mitchou10/michel/commit/b9c6cd3892842f2a41d5221f38e57b5f5e5fb598))
* limit hooks to their stage ([7ccb8e5](https://github.com/mitchou10/michel/commit/7ccb8e5ec332de07e51f9747a4c1640c59625868))
* set up the michel package ([bdfc020](https://github.com/mitchou10/michel/commit/bdfc0202d0941fd222b3b6ca057092de0b40a55d))

## [0.2.0-rc.3](https://github.com/mitchou10/michel/compare/v0.2.0-rc.2...v0.2.0-rc.3) (2026-12-24)


### Features

* show scores as badges and discuss any analysis ([2fb049c](https://github.com/mitchou10/michel/commit/2fb049cd5f72cb3c0333dabe43a38a09066e2fb2))

## [0.2.0-rc.2](https://github.com/mitchou10/michel/compare/v0.2.0-rc.1...v0.2.0-rc.2) (2026-12-24)


### Features

* always show the AI score after an analysis ([51a3f93](https://github.com/mitchou10/michel/commit/51a3f932b266b5574020ec662d74fdc005f92e7a))

## [0.2.0-rc.1](https://github.com/mitchou10/michel/compare/v0.2.0-rc...v0.2.0-rc.1) (2026-12-24)


### Features

* show the version in the menu and settings ([7ee4ca8](https://github.com/mitchou10/michel/commit/7ee4ca8b440316605b469860e4b10034e6ce22f8))

## [0.2.0-rc](https://github.com/mitchou10/michel/compare/v0.1.0...v0.2.0-rc) (2026-12-24)


### Features

* add a lightweight assistant bar ([fa89887](https://github.com/mitchou10/michel/commit/fa898879deac86155749dfcdc860637942604e4a))
* add a processes tab ([5110415](https://github.com/mitchou10/michel/commit/5110415e0c4f33ea298a5c3d86799ade3c890266))
* add actions behind explicit user consent ([125cf3b](https://github.com/mitchou10/michel/commit/125cf3b77be81eab72b2dc2170d2ba92ff82f1a9))
* add local trust analysis ([a63ce28](https://github.com/mitchou10/michel/commit/a63ce28b491b496757a4e9dffd6e8ca5425f6f96))
* add phrase understanding and login setup ([6dfb509](https://github.com/mitchou10/michel/commit/6dfb509382da47d229225052ae414703a43989d7))
* add settings and close buttons to the bar ([2140218](https://github.com/mitchou10/michel/commit/214021833fb92de58a81effda549b4946d731c34))
* add settings and optional AI opinion ([42e997e](https://github.com/mitchou10/michel/commit/42e997ed062070cf7233d295eb9aba51e959fe68))
* add slash commands to the bar ([3388c6b](https://github.com/mitchou10/michel/commit/3388c6b207309158ea1ca38f1fd0856208593b03))
* add terminal and notification rendering ([ef80278](https://github.com/mitchou10/michel/commit/ef80278be1ec324c20cea9020ccf7c9fc35848ba))
* add the GTK desktop window ([2faf788](https://github.com/mitchou10/michel/commit/2faf788d6f8a6e969c9327931a98b7e3a7cf68a4))
* alert when a download looks suspicious ([b0584dd](https://github.com/mitchou10/michel/commit/b0584dd4d3268c24d1e709917f76da563c07a354))
* alert when a process looks suspicious ([c811b9e](https://github.com/mitchou10/michel/commit/c811b9edb6d206a70452ae5a53a29e177f29c575))
* ask for the AI address and key when none is set ([ef5ded8](https://github.com/mitchou10/michel/commit/ef5ded8b79461c350765f965d56c4a4177411e21))
* ask the AI about any item, with consent ([e90d62c](https://github.com/mitchou10/michel/commit/e90d62cfb051fd34c6a4f55ef693663f01741254))
* chart daily usage and estimate its cost ([2457cc6](https://github.com/mitchou10/michel/commit/2457cc669522a891ea859e20dc2605fc07ec7eea))
* check the origin of running processes ([7aa8131](https://github.com/mitchou10/michel/commit/7aa8131cfb1716ecec4f51e855be25428fbdb148))
* check what is copied, by notification or shortcut ([03cd977](https://github.com/mitchou10/michel/commit/03cd9772c04d5c8ad2007834e82c826ea217fa09))
* check where programs come from ([2a6cd53](https://github.com/mitchou10/michel/commit/2a6cd5346d46f5e35698f6803b748ff2b3126982))
* choose the model from the service's list ([5f4935d](https://github.com/mitchou10/michel/commit/5f4935d2280c3f77ebeb27cd4fc6ab365a3c081e))
* group the bar options in a labelled menu ([1a8966b](https://github.com/mitchou10/michel/commit/1a8966b5339d86e572574a93aa1d3d0c24e7fb96))
* hold saved conversations in the bar ([c844265](https://github.com/mitchou10/michel/commit/c844265e0295a00837f5cd0eaf80031e8fc06203))
* let the AI investigate by reading files, with consent ([21daa7c](https://github.com/mitchou10/michel/commit/21daa7c44490c4076a30d9170f396569d425abef))
* let the AI propose a command and analyse its result ([07da95f](https://github.com/mitchou10/michel/commit/07da95f5e4990f679ff58d05a019856758ca7e2f))
* let the user choose the language ([a6ec4d7](https://github.com/mitchou10/michel/commit/a6ec4d7cf788909f0c2c1958663b03beecd5786a))
* look at the network, autostart and parent of processes ([6e759f4](https://github.com/mitchou10/michel/commit/6e759f4377ee7c766671c7335ba922e4cd98d5bc))
* look inside archives and packages ([72a8e57](https://github.com/mitchou10/michel/commit/72a8e5764e3cf6f4dcc7590240dd0d41030429cb))
* open checks and processes from the bar ([f7851a2](https://github.com/mitchou10/michel/commit/f7851a28ba816063094b80912cecf2f044cdb992))
* score running processes and stop them with consent ([9e927ef](https://github.com/mitchou10/michel/commit/9e927efdc99f2574a1408d49d8bd1e97eef925a0))
* show the latest message first in the bar ([59c335f](https://github.com/mitchou10/michel/commit/59c335fbf103f9d9397aac09fb06912c99c3ed8f))
* show the model, tokens and cost of each AI message ([02d838e](https://github.com/mitchou10/michel/commit/02d838e06a6ad3acc4b624487df359a20553af6e))
* show the site a file was downloaded from ([f2b85d4](https://github.com/mitchou10/michel/commit/f2b85d41c1ff7776a741e84298357fffa7939195))
* show token usage and add a way back to the bar ([4b7db32](https://github.com/mitchou10/michel/commit/4b7db32e6177d0ae6e367d0c1408504acc62f24a))
* stream the AI answers in the bar ([34839ba](https://github.com/mitchou10/michel/commit/34839bae573fa177b0db1984c39ba4a794a54a6c))
* timestamp the messages of a conversation ([956b309](https://github.com/mitchou10/michel/commit/956b30921ebbe9110f40f89760bdc510a1a23d06))


### Bug Fixes

* keep the bar open when switching to another app ([25d56d9](https://github.com/mitchou10/michel/commit/25d56d9d5a1c91f969e3a86391cb1ad42580145d))
* make unknown items easier to tell apart ([a868399](https://github.com/mitchou10/michel/commit/a8683998928e7fc4130a646598a062cd1a673cd0))
* trust compiled programs that match their package ([c08df48](https://github.com/mitchou10/michel/commit/c08df48868b860c394a207a369102aeea3cb4d66))


### Code Refactoring

* make the code pass type and dead code checks ([90750f4](https://github.com/mitchou10/michel/commit/90750f44a63d3d5c9e88ad46b1dbcdfa4907602e))
* remove the Mattermost bot ([46c117f](https://github.com/mitchou10/michel/commit/46c117f2aa29435b725a6027cf1e31594c605380))


### Dependencies

* add a script to regenerate screenshots ([60db8c7](https://github.com/mitchou10/michel/commit/60db8c757c3ddd3878221ca5295400556cf44f50))
* check every commit with pre-commit ([b9c6cd3](https://github.com/mitchou10/michel/commit/b9c6cd3892842f2a41d5221f38e57b5f5e5fb598))
* limit hooks to their stage ([7ccb8e5](https://github.com/mitchou10/michel/commit/7ccb8e5ec332de07e51f9747a4c1640c59625868))
* set up the michel package ([bdfc020](https://github.com/mitchou10/michel/commit/bdfc0202d0941fd222b3b6ca057092de0b40a55d))
