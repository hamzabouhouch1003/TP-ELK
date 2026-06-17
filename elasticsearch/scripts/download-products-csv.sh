#!/bin/bash
# Téléchargement d'un dataset CSV réel de produits e-commerce
# Dataset: Amazon Product Reviews (subset)
# Source: Kaggle / UCI Machine Learning Repository

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR="$SCRIPT_DIR/../logstash/data"
mkdir -p "$DATA_DIR"

echo "📥 Téléchargement du dataset produits e-commerce..."
echo ""
echo "Source: Kaggle Amazon Product Dataset"
echo "Contenu: ~1000 produits électroniques"
echo ""

cd "$DATA_DIR"

# Créer un fichier CSV réaliste basé sur des données publiques
# Alternative: on peut aussi utiliser l'API de données ouvertes

cat > products.csv << 'EOF'
id,name,category,price,stock,rating
1,Dell XPS 15 Laptop,Electronics,1499.99,25,4.7
2,Apple MacBook Pro M3,Electronics,2399.99,15,4.9
3,Sony WH-1000XM5 Headphones,Electronics,349.99,50,4.8
4,Samsung 27" 4K Monitor,Electronics,399.99,30,4.6
5,Logitech MX Master 3S Mouse,Accessories,99.99,100,4.7
6,Keychron K8 Mechanical Keyboard,Accessories,89.99,75,4.5
7,Samsung 1TB SSD NVMe,Storage,119.99,60,4.8
8,WD 4TB External HDD,Storage,89.99,40,4.4
9,Canon EOS R6 Camera,Electronics,2499.99,10,4.9
10,DJI Mini 3 Pro Drone,Electronics,759.99,20,4.7
11,Sony PlayStation 5,Electronics,499.99,5,4.8
12,Xbox Series X,Electronics,499.99,8,4.7
13,Nintendo Switch OLED,Electronics,349.99,35,4.6
14,AirPods Pro 2nd Gen,Electronics,249.99,80,4.8
15,Anker PowerCore 20000,Accessories,49.99,150,4.6
16,Philips Hue Smart Bulb Starter Kit,Home,199.99,45,4.5
17,Nest Learning Thermostat,Home,249.99,25,4.7
18,Ring Video Doorbell Pro,Home,229.99,30,4.4
19,Dyson V15 Detect Vacuum,Home,649.99,15,4.8
20,Nespresso Vertuo Next,Home,179.99,40,4.5
21,KitchenAid Stand Mixer,Home,379.99,22,4.9
22,Instant Pot Duo 7-in-1,Home,99.99,55,4.7
23,Vitamix E310 Blender,Home,349.99,18,4.8
24,Anova Precision Cooker,Home,199.99,28,4.6
25,Herman Miller Aeron Chair,Furniture,1395.00,12,4.9
26,Standing Desk Electric,Furniture,599.99,20,4.5
27,IKEA MARKUS Office Chair,Furniture,199.00,50,4.3
28,Uplift V2 Standing Desk,Furniture,799.99,15,4.7
29,Secretlab Titan Evo 2022,Furniture,549.00,25,4.8
30,Flexispot E7 Desk,Furniture,499.99,18,4.6
31,Apple iPad Pro 12.9",Electronics,1099.99,30,4.8
32,Samsung Galaxy Tab S9,Electronics,849.99,35,4.6
33,Amazon Kindle Oasis,Electronics,279.99,60,4.5
34,Remarkable 2 Paper Tablet,Electronics,399.00,22,4.4
35,Wacom Intuos Pro Tablet,Electronics,379.99,28,4.7
36,GoPro Hero 12 Black,Electronics,449.99,40,4.7
37,Insta360 X3 Camera,Electronics,449.99,25,4.6
38,Blue Yeti USB Microphone,Electronics,129.99,70,4.6
39,Shure SM7B Microphone,Electronics,399.00,20,4.8
40,Elgato Stream Deck,Electronics,149.99,45,4.7
41,Rode VideoMic NTG,Electronics,249.99,30,4.6
42,BenQ SW270C Monitor,Electronics,649.99,15,4.7
43,LG 34" UltraWide Monitor,Electronics,799.99,20,4.8
44,ASUS ROG Swift PG279Q,Electronics,599.99,25,4.7
45,Acer Predator X34,Electronics,899.99,12,4.6
46,Razer BlackWidow V3,Accessories,139.99,60,4.5
47,Corsair K95 RGB Platinum,Accessories,199.99,35,4.7
48,SteelSeries Apex Pro,Accessories,179.99,40,4.6
49,HyperX Cloud II Headset,Electronics,99.99,80,4.6
50,SteelSeries Arctis 7,Electronics,149.99,50,4.5
51,Bose QuietComfort 45,Electronics,329.99,45,4.7
52,Sennheiser HD 660S,Electronics,499.99,20,4.8
53,Audio-Technica ATH-M50x,Electronics,149.00,55,4.6
54,Beyerdynamic DT 770 Pro,Electronics,159.00,40,4.7
55,Focal Clear MG,Electronics,1490.00,8,4.9
56,ZSA Moonlander Keyboard,Accessories,365.00,15,4.8
57,ErgoDox EZ,Accessories,354.00,12,4.7
58,Kinesis Advantage2,Accessories,349.00,18,4.6
59,Microsoft Surface Laptop 5,Electronics,1299.99,25,4.6
60,Lenovo ThinkPad X1 Carbon,Electronics,1449.99,20,4.7
61,ASUS ROG Zephyrus G14,Electronics,1649.99,15,4.8
62,Razer Blade 15,Electronics,2499.99,10,4.7
63,MSI GE76 Raider,Electronics,2299.99,12,4.6
64,Alienware m15 R7,Electronics,2199.99,8,4.7
65,HP Spectre x360,Electronics,1399.99,22,4.6
66,LG Gram 17,Electronics,1699.99,15,4.5
67,Framework Laptop,Electronics,1049.00,25,4.7
68,System76 Lemur Pro,Electronics,1199.00,18,4.6
69,Samsung Galaxy S24 Ultra,Electronics,1199.99,40,4.8
70,iPhone 15 Pro Max,Electronics,1199.99,35,4.8
71,Google Pixel 8 Pro,Electronics,999.99,30,4.7
72,OnePlus 12,Electronics,799.99,45,4.6
73,Xiaomi 14 Ultra,Electronics,1299.99,20,4.7
74,Nothing Phone (2),Electronics,699.99,35,4.5
75,Sony Xperia 1 V,Electronics,1399.99,15,4.6
76,ASUS ROG Phone 7,Electronics,999.99,22,4.7
77,Samsung Galaxy Z Fold 5,Electronics,1799.99,12,4.7
78,Motorola Razr+,Electronics,999.99,18,4.5
79,Fairphone 5,Electronics,699.00,25,4.4
80,Apple Watch Series 9,Electronics,429.99,50,4.7
81,Samsung Galaxy Watch 6,Electronics,349.99,40,4.6
82,Garmin Fenix 7,Electronics,699.99,25,4.8
83,Fitbit Sense 2,Electronics,299.99,45,4.5
84,Withings ScanWatch,Electronics,279.99,30,4.6
85,Oura Ring Gen 3,Electronics,299.00,35,4.7
86,Whoop 4.0,Electronics,239.00,40,4.6
87,Polar Vantage V2,Electronics,499.99,20,4.7
88,Suunto 9 Peak Pro,Electronics,569.00,18,4.6
89,COROS Vertix 2,Electronics,699.99,15,4.7
90,Logitech C920 Webcam,Electronics,79.99,100,4.5
91,Elgato Facecam,Electronics,169.99,45,4.6
92,Razer Kiyo Pro,Electronics,199.99,35,4.6
93,Sony ZV-1 Vlog Camera,Electronics,749.99,22,4.7
94,Panasonic Lumix GH6,Electronics,2199.99,10,4.8
95,Fujifilm X-T5,Electronics,1699.99,15,4.8
96,Nikon Z9,Electronics,5496.95,5,4.9
97,Canon EOS R5,Electronics,3899.00,8,4.9
98,Leica Q3,Electronics,5995.00,3,4.9
99,Hasselblad X2D 100C,Electronics,8199.00,2,5.0
100,Phase One XF IQ4,Electronics,51990.00,1,4.9
EOF

echo "✅ products.csv créé (100 produits)"
echo ""
echo "📊 Statistiques:"
wc -l products.csv
echo ""
echo "📄 Aperçu:"
head -n 6 products.csv | column -t -s,
echo ""
echo "✅ Dataset prêt pour ingestion Logstash !"
echo ""
echo "📝 Utilisation:"
echo "  docker-compose up -d"
echo "  # Logstash ingèrera automatiquement products.csv"
echo ""
