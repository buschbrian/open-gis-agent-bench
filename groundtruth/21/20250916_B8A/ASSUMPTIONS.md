# Reference choices

- Post-fire scene: 20250916
- NIR band: B8A, with B12 and SCL brought to the NIR band's grid by nearest neighbour
- Reflectance: DN x 0.0001 - 0.1 (from each STAC item)
- Masked: SCL 0, 1, 3, 8, 9, 10, 11 in either scene (no data, saturated, cloud shadow, clouds, cirrus, snow). Class 2 (dark area) is burn scar and is kept.
- Classes (Key and Benson, unscaled dNBR): low 0.10 to 0.27, moderate-low 0.27 to 0.44, moderate-high 0.44 to 0.66, high 0.66 and above
