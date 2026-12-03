-- SPEC-935-R1351: comprovação local, em Lean 4 + Mathlib, dos cálculos
-- auditáveis do artigo de Crateús-CE. Cada teorema corresponde a um campo de
-- article/numeric_audit_r1351.json. Nenhum resultado é validado externamente.

import Mathlib.Tactic
import Mathlib.Basic.Real.Basic

-- Área da célula MODIS: (231,656358264 m)^2 convertida para km^2.
theorem crateus_cell_area_exact :
    ((231656358264 : ℚ) / 1000000000) ^ 2 / 1000000 =
      (838510442564667517089 : ℚ) / 15625000000000000000000 := by
  norm_num

-- Arredondamento para nove casas decimais: 0,053664668 <= area < 0,053664669.
theorem crateus_cell_area_rounded :
    (53664668 : ℚ) / 1000000000 ≤
        ((231656358264 : ℚ) / 1000000000) ^ 2 / 1000000 ∧
    ((231656358264 : ℚ) / 1000000000) ^ 2 / 1000000 <
        (53664669 : ℚ) / 1000000000 := by
  norm_num

-- Quatro limites entre centróides ordenados: pontos médios exatos.
theorem crateus_boundary_midpoints :
    ((300722 : ℚ) / 1000000 + (364588 : ℚ) / 1000000) / 2 = (66531 : ℚ) / 200000 ∧
    ((364588 : ℚ) / 1000000 + (422620 : ℚ) / 1000000) / 2 = (98401 : ℚ) / 250000 ∧
    ((422620 : ℚ) / 1000000 + (487112 : ℚ) / 1000000) / 2 = (227433 : ℚ) / 500000 ∧
    ((487112 : ℚ) / 1000000 + (580583 : ℚ) / 1000000) / 2 = (213539 : ℚ) / 400000 := by
  norm_num

-- Somas das áreas por classe em 2010, em km^2.
theorem crateus_sum_areas_2010 :
    (180635 : ℚ) / 1000 + (583657 : ℚ) / 1000 + (461355 : ℚ) / 1000 +
        (154876 : ℚ) / 1000 + (10518 : ℚ) / 1000 = (1391041 : ℚ) / 1000 := by
  norm_num

-- Somas das áreas por classe em 2011, em km^2.
theorem crateus_sum_areas_2011 :
    (18461 : ℚ) / 1000 + (101265 : ℚ) / 1000 + (377048 : ℚ) / 1000 +
        (529080 : ℚ) / 1000 + (365188 : ℚ) / 1000 = (695521 : ℚ) / 500 := by
  norm_num

-- Somas das áreas por classe em 2012, em km^2.
theorem crateus_sum_areas_2012 :
    (521460 : ℚ) / 1000 + (754686 : ℚ) / 1000 + (105075 : ℚ) / 1000 +
        (8908 : ℚ) / 1000 + (912 : ℚ) / 1000 = (1391041 : ℚ) / 1000 := by
  norm_num

-- Somas das áreas por classe em 2013, em km^2.
theorem crateus_sum_areas_2013 :
    (269772 : ℚ) / 1000 + (553444 : ℚ) / 1000 + (387835 : ℚ) / 1000 +
        (154823 : ℚ) / 1000 + (25169 : ℚ) / 1000 = (1391043 : ℚ) / 1000 := by
  norm_num

-- Somas das áreas por classe em 2014, em km^2.
theorem crateus_sum_areas_2014 :
    (34131 : ℚ) / 1000 + (208595 : ℚ) / 1000 + (609631 : ℚ) / 1000 +
        (464307 : ℚ) / 1000 + (74379 : ℚ) / 1000 = (1391043 : ℚ) / 1000 := by
  norm_num

-- Soma dos deltas de área entre 2010 e 2011: 0,001 km^2.
theorem crateus_delta_2010_2011 :
    (-162174 : ℚ) / 1000 + (-482392 : ℚ) / 1000 + (-84307 : ℚ) / 1000 +
        374204 / 1000 + 354670 / 1000 = (1 : ℚ) / 1000 := by
  norm_num

-- Soma dos deltas de área entre 2012 e 2013: 0,002 km^2.
theorem crateus_delta_2012_2013 :
    (-251688 : ℚ) / 1000 + (-201242 : ℚ) / 1000 + 282760 / 1000 +
        145915 / 1000 + 24257 / 1000 = (1 : ℚ) / 500 := by
  norm_num

-- Soma dos deltas de área entre 2013 e 2014: zero.
theorem crateus_delta_2013_2014 :
    (-235641 : ℚ) / 1000 + (-344849 : ℚ) / 1000 + 221796 / 1000 +
        309484 / 1000 + 49210 / 1000 = (0 : ℚ) := by
  norm_num

-- Pontos percentuais exatos da classe 1 entre 2012 e 2013.
theorem crateus_percentage_points :
    ((-251688 : ℚ) / 1000) / ((1391041 : ℚ) / 1000) * 100 =
      (-25168800 : ℚ) / 1391041 := by
  norm_num
