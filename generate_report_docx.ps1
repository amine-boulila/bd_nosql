param(
    [string]$OutputPath = "rapport\Rapport_Projet_NoSQL_Amine_Boulila.docx"
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$outputFullPath = Join-Path $projectRoot $OutputPath
$outputDirectory = Split-Path -Parent $outputFullPath
if (-not (Test-Path $outputDirectory)) {
    New-Item -ItemType Directory -Path $outputDirectory | Out-Null
}

$buildRoot = Join-Path $outputDirectory ".docx_build"
if (Test-Path $buildRoot) {
    Remove-Item -Recurse -Force $buildRoot
}

New-Item -ItemType Directory -Force -Path $buildRoot | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $buildRoot "_rels") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $buildRoot "docProps") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $buildRoot "word") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $buildRoot "word\_rels") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $buildRoot "word\media") | Out-Null

function Escape-Xml {
    param([string]$Text)
    if ($null -eq $Text) { return "" }
    return [System.Security.SecurityElement]::Escape($Text)
}

function Add-Paragraph {
    param(
        [System.Text.StringBuilder]$Builder,
        [string]$Text,
        [string]$Align = "left",
        [int]$Size = 22,
        [switch]$Bold,
        [switch]$Italic,
        [string]$Font = "Calibri"
    )

    $runs = New-Object System.Text.StringBuilder
    $lines = $Text -split "`r?`n"
    for ($i = 0; $i -lt $lines.Count; $i++) {
        $escaped = Escape-Xml $lines[$i]
        [void]$runs.Append("<w:r><w:rPr>")
        [void]$runs.Append("<w:rFonts w:ascii=`"$Font`" w:hAnsi=`"$Font`"/>")
        if ($Bold) { [void]$runs.Append("<w:b/>") }
        if ($Italic) { [void]$runs.Append("<w:i/>") }
        [void]$runs.Append("<w:sz w:val=`"$Size`"/><w:szCs w:val=`"$Size`"/></w:rPr>")
        [void]$runs.Append("<w:t xml:space=`"preserve`">$escaped</w:t></w:r>")
        if ($i -lt ($lines.Count - 1)) {
            [void]$runs.Append("<w:r><w:br/></w:r>")
        }
    }

    [void]$Builder.Append("<w:p><w:pPr><w:jc w:val=`"$Align`"/><w:spacing w:after=`"120`"/></w:pPr>$runs</w:p>")
}

function Add-BlankParagraph {
    param([System.Text.StringBuilder]$Builder)
    [void]$Builder.Append("<w:p><w:r><w:t xml:space=`"preserve`"> </w:t></w:r></w:p>")
}

function Add-PageBreak {
    param([System.Text.StringBuilder]$Builder)
    [void]$Builder.Append("<w:p><w:r><w:br w:type=`"page`"/></w:r></w:p>")
}

function Add-ImageParagraph {
    param(
        [System.Text.StringBuilder]$Builder,
        [string]$RelId,
        [Int64]$Cx,
        [Int64]$Cy,
        [int]$DocPrId,
        [string]$Name
    )

    $imageXml = @"
<w:p>
  <w:pPr><w:jc w:val="center"/><w:spacing w:after="120"/></w:pPr>
  <w:r>
    <w:drawing>
      <wp:inline distT="0" distB="0" distL="0" distR="0"
        xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">
        <wp:extent cx="$Cx" cy="$Cy"/>
        <wp:docPr id="$DocPrId" name="$Name"/>
        <a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
          <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
            <pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
              <pic:nvPicPr>
                <pic:cNvPr id="$DocPrId" name="$Name"/>
                <pic:cNvPicPr/>
              </pic:nvPicPr>
              <pic:blipFill>
                <a:blip r:embed="$RelId" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/>
                <a:stretch><a:fillRect/></a:stretch>
              </pic:blipFill>
              <pic:spPr>
                <a:xfrm><a:off x="0" y="0"/><a:ext cx="$Cx" cy="$Cy"/></a:xfrm>
                <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
              </pic:spPr>
            </pic:pic>
          </a:graphicData>
        </a:graphic>
      </wp:inline>
    </w:drawing>
  </w:r>
</w:p>
"@
    [void]$Builder.Append($imageXml)
}

function Add-CodeBlock {
    param(
        [System.Text.StringBuilder]$Builder,
        [string]$Text
    )
    Add-Paragraph -Builder $Builder -Text $Text -Align "left" -Size 18 -Font "Consolas"
}

$imageRelationshipBuilder = New-Object System.Text.StringBuilder
$imageIndex = 1
$relationshipIndex = 2
[void]$imageRelationshipBuilder.Append('<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>')

function Register-Image {
    param(
        [string]$RelativePath,
        [double]$WidthInches
    )

    $fullPath = Join-Path $projectRoot $RelativePath
    if (-not (Test-Path $fullPath)) {
        throw "Image introuvable: $RelativePath"
    }

    $image = [System.Drawing.Image]::FromFile($fullPath)
    try {
        $cx = [Int64]($WidthInches * 914400)
        $cy = [Int64]($cx * $image.Height / $image.Width)
    }
    finally {
        $image.Dispose()
    }

    $extension = [System.IO.Path]::GetExtension($fullPath).ToLower()
    $mediaName = "image$imageIndex$extension"
    Copy-Item $fullPath (Join-Path $buildRoot "word\media\$mediaName") -Force

    $relId = "rId$relationshipIndex"
    [void]$imageRelationshipBuilder.Append("<Relationship Id=`"$relId`" Type=`"http://schemas.openxmlformats.org/officeDocument/2006/relationships/image`" Target=`"media/$mediaName`"/>")

    $info = [PSCustomObject]@{
        RelId = $relId
        Cx = $cx
        Cy = $cy
        DocPrId = $imageIndex
        Name = [System.IO.Path]::GetFileName($fullPath)
    }

    $script:relationshipIndex++
    $script:imageIndex++
    return $info
}

$body = New-Object System.Text.StringBuilder
$figureNumber = 1

function Add-Figure {
    param(
        [System.Text.StringBuilder]$Builder,
        [string]$RelativePath,
        [double]$WidthInches,
        [string]$Caption
    )

    $imageInfo = Register-Image -RelativePath $RelativePath -WidthInches $WidthInches
    Add-ImageParagraph -Builder $Builder -RelId $imageInfo.RelId -Cx $imageInfo.Cx -Cy $imageInfo.Cy -DocPrId $imageInfo.DocPrId -Name $imageInfo.Name
    Add-Paragraph -Builder $Builder -Text ("Figure $script:figureNumber - $Caption") -Align "center" -Size 18 -Italic
    Add-BlankParagraph -Builder $Builder
    $script:figureNumber++
}

$today = Get-Date -Format "dd/MM/yyyy"
$mongoResult = (Get-Content (Join-Path $projectRoot "capture\resultat\resulta_mongo.txt") | Select-Object -First 40) -join "`n"
$cassandraResult = (Get-Content (Join-Path $projectRoot "capture\resultat\resulta-candra.txt") | Select-Object -First 30) -join "`n"
$neo4jResult = (Get-Content (Join-Path $projectRoot "capture\resultat\resulta_neo4j.txt") | Select-Object -First 30) -join "`n"

$utmLogo = Register-Image -RelativePath "capture\logo\images (2).png" -WidthInches 1.6
$fstLogo = Register-Image -RelativePath "capture\logo\images.png" -WidthInches 2.6
Add-ImageParagraph -Builder $body -RelId $utmLogo.RelId -Cx $utmLogo.Cx -Cy $utmLogo.Cy -DocPrId $utmLogo.DocPrId -Name $utmLogo.Name
Add-ImageParagraph -Builder $body -RelId $fstLogo.RelId -Cx $fstLogo.Cx -Cy $fstLogo.Cy -DocPrId $fstLogo.DocPrId -Name $fstLogo.Name
Add-BlankParagraph -Builder $body
Add-Paragraph -Builder $body -Text "Universite de Tunis El Manar" -Align "center" -Size 24 -Bold
Add-Paragraph -Builder $body -Text "Faculte des Sciences de Tunis" -Align "center" -Size 24 -Bold
Add-BlankParagraph -Builder $body
Add-Paragraph -Builder $body -Text "Rapport du projet de migration NoSQL" -Align "center" -Size 34 -Bold
Add-Paragraph -Builder $body -Text "Plateforme de social e-commerce / marketplace" -Align "center" -Size 28 -Italic
Add-BlankParagraph -Builder $body
Add-Paragraph -Builder $body -Text "Etudiant : Amine Boulila" -Align "center" -Size 24
Add-Paragraph -Builder $body -Text "Niveau : IGL4" -Align "center" -Size 24
Add-Paragraph -Builder $body -Text "Matiere : BD NoSQL" -Align "center" -Size 24
Add-Paragraph -Builder $body -Text "Enseignante : Houda Alaya" -Align "center" -Size 24
Add-Paragraph -Builder $body -Text "Annee universitaire : 2025-2026" -Align "center" -Size 24
Add-Paragraph -Builder $body -Text "Date : $today" -Align "center" -Size 22
Add-PageBreak -Builder $body

Add-Paragraph -Builder $body -Text "Sommaire" -Align "left" -Size 30 -Bold
Add-Paragraph -Builder $body -Text "1. Introduction" -Size 22
Add-Paragraph -Builder $body -Text "2. Presentation generale du projet" -Size 22
Add-Paragraph -Builder $body -Text "3. Modelisation relationnelle sous PostgreSQL" -Size 22
Add-Paragraph -Builder $body -Text "4. Migration vers MongoDB" -Size 22
Add-Paragraph -Builder $body -Text "5. Migration vers Cassandra" -Size 22
Add-Paragraph -Builder $body -Text "6. Migration vers Neo4j" -Size 22
Add-Paragraph -Builder $body -Text "7. Comparaison des modeles" -Size 22
Add-Paragraph -Builder $body -Text "8. Conclusion" -Size 22
Add-Paragraph -Builder $body -Text "9. Annexes : resultats de validation" -Size 22
Add-PageBreak -Builder $body

Add-Paragraph -Builder $body -Text "1. Introduction" -Size 30 -Bold
Add-Paragraph -Builder $body -Text "L'objectif de ce projet est de montrer comment un meme domaine applicatif peut etre represente dans plusieurs paradigmes de bases de donnees. Le domaine choisi est une plateforme de social e-commerce dans laquelle des utilisateurs publient des produits, passent des commandes, laissent des avis, consultent des produits et suivent d'autres utilisateurs." -Size 22
Add-Paragraph -Builder $body -Text "Le travail a ete organise comme une chaine de migration de donnees. La base PostgreSQL sert de source de verite relationnelle. Les donnees sont ensuite transformees en documents MongoDB, puis denormalisees dans Cassandra autour des requetes importantes, et enfin converties en graphe Neo4j pour analyser les relations entre utilisateurs, produits et categories." -Size 22

Add-Paragraph -Builder $body -Text "2. Presentation generale du projet" -Size 30 -Bold
Add-Paragraph -Builder $body -Text "Le projet a ete implemente avec des scripts Python afin d'automatiser l'initialisation des donnees et les conversions successives. PostgreSQL et MongoDB sont utilises localement sur la machine de travail. Cassandra et Neo4j sont demarres via Docker Compose, ce qui permet de reproduire facilement les parties NoSQL du projet." -Size 22
Add-Paragraph -Builder $body -Text "Le flux de migration obtenu est le suivant : PostgreSQL -> MongoDB -> Cassandra -> Neo4j. Cette progression permet de montrer que la modelisation des donnees evolue selon le type de base utilise et selon les besoins fonctionnels ou analytiques." -Size 22
Add-Paragraph -Builder $body -Text "Le jeu de donnees genere comprend 20 utilisateurs, 8 categories, 50 produits, 40 commandes, 100 lignes de commande, 40 paiements, 60 avis, 45 relations de suivi et 220 consultations de produits. Ces volumes sont suffisants pour illustrer les quatre modeles sans rendre le projet inutilement complexe." -Size 22

Add-Paragraph -Builder $body -Text "3. Modelisation relationnelle sous PostgreSQL" -Size 30 -Bold
Add-Paragraph -Builder $body -Text "La premiere etape du projet consiste a construire un schema relationnel normalise. Les tables principales sont users, categories, products, orders, order_items, payments, reviews, follows et product_views. Chaque table represente une entite ou une relation precise, et les liens sont garantis par des cles primaires et etrangeres." -Size 22
Add-Paragraph -Builder $body -Text "Ce choix est adapte a une base de donnees transactionnelle car il limite la redondance et assure l'integrite des donnees. Par exemple, les produits referencent leur vendeur et leur categorie, les commandes referencent l'acheteur, et les lignes de commande permettent de stocker plusieurs produits pour une meme commande." -Size 22
Add-Figure -Builder $body -RelativePath "capture\1.PNG" -WidthInches 6.3 -Caption "Execution du script d'initialisation PostgreSQL avec insertion des donnees de test."
Add-Figure -Builder $body -RelativePath "capture\postgres2.PNG" -WidthInches 3.0 -Caption "Liste des tables du schema relationnel dans PostgreSQL."
Add-Figure -Builder $body -RelativePath "capture\postgres.PNG" -WidthInches 6.3 -Caption "Verification des donnees de la table products dans pgAdmin."
Add-Paragraph -Builder $body -Text "La capture precedente montre que le schema a bien ete cree et que les produits sont stockes sous forme tabulaire. Cette representation est claire et rigoureuse, mais elle exige des jointures pour reconstruire des objets applicatifs complets comme une commande avec ses lignes ou un produit avec ses avis." -Size 22

Add-Paragraph -Builder $body -Text "4. Migration vers MongoDB" -Size 30 -Bold
Add-Paragraph -Builder $body -Text "La migration PostgreSQL vers MongoDB transforme les tables relationnelles en documents. Trois collections principales sont creees : users, products et orders. Les avis sont integres dans les documents produits, les lignes de commande sont integrees dans les documents de commande, et les profils utilisateurs conservent egalement les relations de suivi et l'historique de consultation." -Size 22
Add-Paragraph -Builder $body -Text "Cette approche reduit le besoin de jointures cote application. Un document produit peut etre lu directement avec sa categorie, ses attributs et ses avis. De meme, une commande peut etre recuperee avec ses articles, le paiement et l'adresse de livraison dans une seule structure JSON." -Size 22
Add-Figure -Builder $body -RelativePath "capture\2.PNG" -WidthInches 5.4 -Caption "Execution de la migration PostgreSQL vers MongoDB."
Add-Figure -Builder $body -RelativePath "capture\mongo2.PNG" -WidthInches 2.4 -Caption "Collections MongoDB generees apres la migration."
Add-Figure -Builder $body -RelativePath "capture\mongodb.PNG" -WidthInches 6.3 -Caption "Visualisation des documents products dans MongoDB."
Add-Paragraph -Builder $body -Text "Dans cette phase, la modelisation n'est plus normalisee au sens relationnel. Une partie des donnees est dupliquee volontairement pour simplifier les lectures frequentes. Cela illustre bien la logique document-oriented de MongoDB." -Size 22

Add-Paragraph -Builder $body -Text "5. Migration vers Cassandra" -Size 30 -Bold
Add-Paragraph -Builder $body -Text "La migration suivante ne cherche pas a reproduire les entites d'origine. Elle construit plutot des tables orientees requetes, ce qui est la logique attendue dans Cassandra. Quatre tables sont crees pour repondre a quatre besoins de lecture : orders_by_user, product_views_by_user, reviews_by_product et top_products_by_category." -Size 22
Add-Paragraph -Builder $body -Text "Les donnees y sont denormalisees afin que chaque lecture soit simple et performante. Le partitionnement et les colonnes de clustering permettent de regrouper les lignes par utilisateur, par produit ou par categorie tout en controlant l'ordre de tri a l'interieur d'une partition." -Size 22
Add-Figure -Builder $body -RelativePath "capture\3.PNG" -WidthInches 6.3 -Caption "Execution de la migration MongoDB vers Cassandra."
Add-Figure -Builder $body -RelativePath "capture\cassandra.PNG" -WidthInches 6.3 -Caption "Keyspace marketplace et tables Cassandra orientees requetes."
Add-Figure -Builder $body -RelativePath "capture\cansandra2.PNG" -WidthInches 6.3 -Caption "Consultation de la table orders_by_user dans Cassandra Web."
Add-Figure -Builder $body -RelativePath "capture\casandra3.PNG" -WidthInches 6.3 -Caption "Consultation de la table product_views_by_user dans Cassandra Web."
Add-Paragraph -Builder $body -Text "Cette etape montre clairement le changement de philosophie. Au lieu de modeliser une commande ou un produit de maniere abstraite, on stocke directement les colonnes necessaires aux lectures cibles. Cassandra est donc particulierement adaptee quand les cas d'usage sont connus a l'avance." -Size 22

Add-Paragraph -Builder $body -Text "6. Migration vers Neo4j" -Size 30 -Bold
Add-Paragraph -Builder $body -Text "La derniere etape consiste a construire un graphe dans Neo4j. Les noeuds principaux sont User, Product et Category. Les relations creees sont BOUGHT, REVIEWED, VIEWED, FOLLOWS et BELONGS_TO. Cette representation est tres pertinente pour l'analyse des comportements utilisateurs et des recommandations." -Size 22
Add-Paragraph -Builder $body -Text "Le chargement final montre que le graphe contient 78 noeuds au total, correspondant aux 20 utilisateurs, 50 produits et 8 categories, ainsi qu'un ensemble important de relations entre eux. Les captures Neo4j permettent de verifier visuellement que les interactions attendues ont bien ete generees." -Size 22
Add-Figure -Builder $body -RelativePath "capture\neo.PNG" -WidthInches 2.3 -Caption "Informations globales sur la base Neo4j apres la migration."
Add-Figure -Builder $body -RelativePath "capture\neo2.PNG" -WidthInches 6.3 -Caption "Visualisation des relations FOLLOWS entre utilisateurs dans Neo4j Browser."
Add-Figure -Builder $body -RelativePath "capture\neo3.PNG" -WidthInches 6.3 -Caption "Visualisation des relations BOUGHT, VIEWED et REVIEWED entre utilisateurs et produits."
Add-Paragraph -Builder $body -Text "Neo4j met particulierement en valeur les relations complexes. Il devient naturel d'y exprimer des requetes du type produits vus par des utilisateurs, produits achetes par des utilisateurs suivis, ou categories liees a des comportements d'achat. Cette souplesse est moins naturelle dans les modeles relationnels ou colonnes larges." -Size 22

Add-Paragraph -Builder $body -Text "7. Comparaison des modeles" -Size 30 -Bold
Add-Paragraph -Builder $body -Text "PostgreSQL reste le meilleur choix pour la coherence transactionnelle, les contraintes d'integrite et la gestion d'un schema bien normalise. MongoDB simplifie la lecture d'objets applicatifs complets grace a l'encapsulation de plusieurs informations dans un meme document. Cassandra optimise les acces repetitifs et predefinis en construisant des tables directement adaptees aux requetes. Enfin, Neo4j excelle lorsque la question principale porte sur les relations et les parcours dans un reseau de donnees." -Size 22
Add-Paragraph -Builder $body -Text "Le meme domaine n'est donc pas modele de la meme facon selon le SGBD. Le projet montre que la base de donnees n'est pas seulement un support de stockage, mais qu'elle influence directement l'organisation des donnees, les performances attendues et la maniere d'exprimer les besoins metier." -Size 22

Add-Paragraph -Builder $body -Text "8. Conclusion" -Size 30 -Bold
Add-Paragraph -Builder $body -Text "Ce projet a permis de realiser une chaine complete de migration de donnees a partir d'une base relationnelle PostgreSQL vers trois paradigmes NoSQL differents : MongoDB, Cassandra et Neo4j. Chaque etape a montre un mode de modelisation specifique et une logique d'utilisation propre au moteur choisi." -Size 22
Add-Paragraph -Builder $body -Text "Le resultat final confirme qu'il n'existe pas un modele unique ideal pour tous les usages. Le choix d'un SGBD depend du type d'application, du genre de requetes a executer et du niveau de relation entre les donnees. La comparaison realisee dans ce rapport montre ainsi l'interet pedagogique de remanier un meme domaine dans plusieurs technologies de bases de donnees." -Size 22

Add-Paragraph -Builder $body -Text "9. Annexes : resultats de validation" -Size 30 -Bold
Add-Paragraph -Builder $body -Text "Les extraits suivants proviennent directement des scripts sample_queries.py utilises pour verifier le contenu de MongoDB, Cassandra et Neo4j apres les migrations." -Size 22
Add-Paragraph -Builder $body -Text "9.1 Extrait des requetes MongoDB" -Size 24 -Bold
Add-CodeBlock -Builder $body -Text $mongoResult
Add-Paragraph -Builder $body -Text "9.2 Extrait des requetes Cassandra" -Size 24 -Bold
Add-CodeBlock -Builder $body -Text $cassandraResult
Add-Paragraph -Builder $body -Text "9.3 Extrait des requetes Neo4j" -Size 24 -Bold
Add-CodeBlock -Builder $body -Text $neo4jResult

$documentXml = @"
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:wp14="http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:w10="urn:schemas-microsoft-com:office:word" xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup" xmlns:wpi="http://schemas.microsoft.com/office/word/2010/wordprocessingInk" xmlns:wne="http://schemas.microsoft.com/office/word/2006/wordml" xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" mc:Ignorable="w14 wp14">
  <w:body>
    $body
    <w:sectPr>
      <w:pgSz w:w="11906" w:h="16838"/>
      <w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/>
    </w:sectPr>
  </w:body>
</w:document>
"@

$stylesXml = @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:qFormat/>
  </w:style>
  <w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont">
    <w:name w:val="Default Paragraph Font"/>
  </w:style>
  <w:style w:type="table" w:default="1" w:styleId="TableNormal">
    <w:name w:val="Normal Table"/>
    <w:tblPr/>
    <w:tblStylePr w:type="wholeTable"/>
  </w:style>
</w:styles>
'@

$contentTypesXml = @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>
'@

$packageRelsXml = @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>
'@

$coreXml = @"
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>Rapport du projet de migration NoSQL</dc:title>
  <dc:subject>BD NoSQL</dc:subject>
  <dc:creator>Amine Boulila</dc:creator>
  <cp:keywords>PostgreSQL, MongoDB, Cassandra, Neo4j, NoSQL</cp:keywords>
  <dc:description>Rapport du projet de migration de donnees entre PostgreSQL, MongoDB, Cassandra et Neo4j.</dc:description>
  <cp:lastModifiedBy>Codex</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">$(Get-Date -Format s)Z</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">$(Get-Date -Format s)Z</dcterms:modified>
</cp:coreProperties>
"@

$appXml = @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>Microsoft Office Word</Application>
  <DocSecurity>0</DocSecurity>
  <ScaleCrop>false</ScaleCrop>
  <Company>Universite de Tunis El Manar</Company>
  <LinksUpToDate>false</LinksUpToDate>
  <SharedDoc>false</SharedDoc>
  <HyperlinksChanged>false</HyperlinksChanged>
  <AppVersion>16.0000</AppVersion>
</Properties>
'@

$documentRelsXml = @"
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  $imageRelationshipBuilder
</Relationships>
"@

$utf8 = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText((Join-Path $buildRoot "[Content_Types].xml"), $contentTypesXml, $utf8)
[System.IO.File]::WriteAllText((Join-Path $buildRoot "_rels\.rels"), $packageRelsXml, $utf8)
[System.IO.File]::WriteAllText((Join-Path $buildRoot "docProps\core.xml"), $coreXml, $utf8)
[System.IO.File]::WriteAllText((Join-Path $buildRoot "docProps\app.xml"), $appXml, $utf8)
[System.IO.File]::WriteAllText((Join-Path $buildRoot "word\document.xml"), $documentXml, $utf8)
[System.IO.File]::WriteAllText((Join-Path $buildRoot "word\styles.xml"), $stylesXml, $utf8)
[System.IO.File]::WriteAllText((Join-Path $buildRoot "word\_rels\document.xml.rels"), $documentRelsXml, $utf8)

$tempZip = [System.IO.Path]::ChangeExtension($outputFullPath, ".zip")
if (Test-Path $tempZip) { Remove-Item $tempZip -Force }
if (Test-Path $outputFullPath) { Remove-Item $outputFullPath -Force }
Compress-Archive -Path (Join-Path $buildRoot "*") -DestinationPath $tempZip -Force
Rename-Item -Path $tempZip -NewName ([System.IO.Path]::GetFileName($outputFullPath))
Remove-Item -Recurse -Force $buildRoot

Write-Output "Rapport genere: $outputFullPath"
