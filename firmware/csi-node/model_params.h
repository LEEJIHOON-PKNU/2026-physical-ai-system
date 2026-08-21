#pragma once
// Placeholder decision tree (hand-written rules) -- replaced by
//   ml/.venv/bin/python -m gsense_ml.train --db ../hub/data/gsense.db --export-c ../firmware/csi-node/model_params.h
// once camera-labelled data exists.  Arrays: per node feature index, threshold,
// left/right child (-1 = leaf), class at leaf, purity 0..255.
#include <stdint.h>
#define MODEL_NAME "edge-tree-placeholder"
#define MODEL_N_NODES 13
static const int8_t  MODEL_FEAT[MODEL_N_NODES]  = { 0, 4, 3, 9, 8, 7, -1, -1, -1, -1, -1, -1, -1 };
static const float   MODEL_THR[MODEL_N_NODES]   = { 0.06f, 0.5f, 0.45f, 8.0f, 0.4f, 1.5f, 0, 0, 0, 0, 0, 0, 0 };
static const int16_t MODEL_LEFT[MODEL_N_NODES]  = { 1, 6, 8, 4, 5, 11, -1, -1, -1, -1, -1, -1, -1 };
static const int16_t MODEL_RIGHT[MODEL_N_NODES] = { 2, 3, 7, 10, 12, 9, -1, -1, -1, -1, -1, -1, -1 };
static const uint8_t MODEL_CLASS[MODEL_N_NODES] = { 0, 0, 0, 0, 0, 0, /*6*/0, /*7*/4, /*8*/4, /*9*/1, /*10*/3, /*11*/2, /*12*/3 };
static const uint8_t MODEL_PURITY[MODEL_N_NODES]= { 0, 0, 0, 0, 0, 0, 230, 200, 160, 120, 170, 140, 190 };
// Reading the tree:
//   motion > 0.06 ? (periodicity > 0.45 ? walk(7) : walk(8))
//                 : radar_state <= 0.5 ? empty(6)
//                 : still_min > 8 ? lie(10)
//                 : breath_conf > 0.4 ? lie(12)
//                 : radar_m <= 1.5 ? sit(11) : stand(9)
