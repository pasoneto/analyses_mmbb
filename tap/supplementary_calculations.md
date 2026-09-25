# Supplementary Material: Tap Feature Extraction Calculations

## Overview

This document describes the computational methods used to extract sensorimotor synchronization features from finger-tapping data. The analysis pipeline processes tapping data collected during rhythmic stimuli (musical excerpts or metronome sequences) and self-paced (silence) conditions.

---

## 1. Data Preprocessing

### 1.1 Tempo-Based Segmentation

For stimuli containing tempo changes, tapping data is segmented into distinct windows based on the timing of tempo transitions. Given a set of taps $T = \{t_1, t_2, ..., t_n\}$ and tempo change points $C = \{c_1, c_2, ..., c_m\}$, the data is partitioned into $m + 1$ windows:

$$
W_1 = \{t \in T : t \leq c_1\}
$$

$$
W_i = \{t \in T : c_{i-1} < t \leq c_i\} \quad \text{for } i = 2, ..., m
$$

$$
W_{m+1} = \{t \in T : t > c_m\}
$$

### 1.2 Removal of Initial Taps

To account for entrainment effects at the beginning of each segment, the first $n$ beats (default: $n = 3$) are excluded from analysis. Specifically, all taps occurring at or before the timestamp of the $n$-th beat are removed:

$$
T_{\text{filtered}} = \{t \in T : t > \text{beatTime}_n\}
$$

### 1.3 Outlier Removal

Inter-tap intervals (ITIs) are filtered using the Interquartile Range (IQR) method before computing certain metrics. Given a dataset $X$:

$$
Q_1 = P_{25}(X), \quad Q_3 = P_{75}(X)
$$

$$
\text{IQR} = Q_3 - Q_1
$$

$$
X_{\text{filtered}} = \{x \in X : Q_1 - 1.5 \cdot \text{IQR} \leq x \leq Q_3 + 1.5 \cdot \text{IQR}\}
$$

---

## 2. Feature Calculations

### 2.1 Inter-Tap Interval (ITI)

The inter-tap interval represents the typical time interval between consecutive taps, computed as the median of successive tap differences.

**Definition:**

Given a sequence of tap times $T = \{t_1, t_2, ..., t_n\}$, the inter-tap intervals are:

$$
\Delta t_i = t_{i+1} - t_i \quad \text{for } i = 1, 2, ..., n-1
$$

The ITI is then:

$$
\text{ITI} = \text{median}(\Delta t_1, \Delta t_2, ..., \Delta t_{n-1})
$$

**Units:** milliseconds (ms)

---

### 2.2 Variability

Variability quantifies the consistency of tapping performance, normalized by the participant's tapping rate. This measure captures the spread of inter-tap intervals relative to the central tendency.

**Definition:**

After outlier removal from the inter-tap intervals $\Delta T$:

$$
\text{Variability} = \frac{P_{90}(\Delta T) - P_{10}(\Delta T)}{\text{median}(\Delta T)}
$$

where $P_{10}$ and $P_{90}$ denote the 10th and 90th percentiles, respectively.

**Interpretation:** Lower values indicate more consistent tapping; higher values indicate greater variability. The normalization by median ITI allows comparison across different tempi.

**Units:** dimensionless ratio

---

### 2.3 Drift

Drift measures the systematic change in tapping tempo over the course of a trial. It is computed as the slope of a linear regression of inter-tap intervals against their ordinal position.

**Definition:**

Given inter-tap intervals $\Delta t_1, \Delta t_2, ..., \Delta t_{n-1}$ and their indices $i = 1, 2, ..., n-1$, a linear model is fitted:

$$
\Delta t_i = \beta_0 + \beta_1 \cdot i + \epsilon_i
$$

The drift coefficient is:

$$
\text{Drift} = \beta_1
$$

**Interpretation:**
- $\beta_1 > 0$: Participant is slowing down (increasing ITI over time)
- $\beta_1 < 0$: Participant is speeding up (decreasing ITI over time)
- $\beta_1 \approx 0$: Stable tempo maintenance

**Units:** ms/tap

---

### 2.4 Kuramoto Order Parameter and Phase

The Kuramoto model is used to assess the synchronization between the participant's tapping and the stimulus beat structure, adapted for circular/phase-based analysis.

#### 2.4.1 Metric Level Determination

Before computing the Kuramoto metrics, the participant's performed tempo is matched to the closest metric level (half, original, or double the stimulus tempo).

Given the stimulus tempo $\text{BPM}_{\text{stim}}$, the possible metric levels are:

$$
\text{BPM}_{\text{candidates}} = \left\{\frac{\text{BPM}_{\text{stim}}}{2}, \text{BPM}_{\text{stim}}, 2 \cdot \text{BPM}_{\text{stim}}\right\}
$$

The participant's performed tempo is computed from their median ITI:

$$
\text{BPM}_{\text{performed}} = \frac{60000}{\text{ITI}}
$$

The closest metric level is selected by minimizing the absolute difference:

$$
\text{BPM}_{\text{matched}} = \underset{\text{BPM} \in \text{BPM}_{\text{candidates}}}{\arg\min} |\text{BPM} - \text{BPM}_{\text{performed}}|
$$

#### 2.4.2 Confidence Metric

The confidence in the metric level assignment is computed based on the relative distance to the closest and second-closest candidates:

$$
\text{Confidence} = 1 - \frac{d_1}{d_2}
$$

where $d_1$ and $d_2$ are the distances to the closest and second-closest metric levels, respectively.

**Interpretation:**
- Values close to 1 indicate high confidence (performed tempo is clearly closest to one metric level)
- Values close to 0 indicate low confidence (performed tempo is ambiguous between metric levels)

#### 2.4.3 Order Parameter (Synchronization Strength)

The Kuramoto order parameter quantifies the overall synchronization between taps and the reference beat period.

**Definition:**

Given tap times $T = \{t_1, t_2, ..., t_N\}$ and the inter-beat interval $\text{IBI} = 60 / \text{BPM}_{\text{matched}}$ (in seconds), the complex order parameter is:

$$
R = \frac{1}{N} \sum_{k=1}^{N} e^{i \cdot 2\pi \cdot t_k / \text{IBI}}
$$

The order parameter (synchronization strength) is:

$$
r = |R|
$$

**Interpretation:**
- $r = 1$: Perfect synchronization (all taps occur at the same phase relative to the beat)
- $r = 0$: No synchronization (taps are uniformly distributed across phases)
- Typical values: $0.7 < r < 1$ indicates good synchronization

**Units:** dimensionless, range $[0, 1]$

#### 2.4.4 Phase Angle (Asynchrony)

The mean phase angle indicates the average temporal relationship between taps and beats.

**Definition:**

$$
\phi = \arg(R)
$$

**Interpretation:**
- $\phi = 0$: Taps occur precisely on the beat
- $\phi > 0$: Taps tend to lag behind the beat
- $\phi < 0$: Taps tend to anticipate the beat (typical in human synchronization)

**Units:** radians, range $[-\pi, \pi]$

---

## 3. Special Handling for Self-Paced Conditions

For self-paced (silence) conditions where no external stimulus is present:

- **ITI, Variability, and Drift** are computed directly from the tap sequence without segmentation
- **Kuramoto metrics** (order parameter, phase angle) are not computed (set to NaN)
- **Metric level identification** is not applicable (set to NaN)

---

## 4. Output Variables

| Variable | Description | Units |
|----------|-------------|-------|
| `itic` | Median inter-tap interval | ms |
| `varc` | Normalized variability | dimensionless |
| `driftc` | Tempo drift coefficient | ms/tap |
| `ordc` | Kuramoto order parameter | dimensionless [0,1] |
| `angc` | Kuramoto phase angle | radians |
| `metric_levelc` | Identified metric level | categorical (half/original/double) |
| `bpmc` | BPM at matched metric level | beats per minute |
| `confidencec` | Confidence in metric level assignment | dimensionless [0,1] |

---

## 5. References

- Kuramoto, Y. (1984). Chemical Oscillations, Waves, and Turbulence. Springer-Verlag.
- Repp, B. H. (2005). Sensorimotor synchronization: A review of the tapping literature. *Psychonomic Bulletin & Review*, 12(6), 969-992.
- Repp, B. H., & Su, Y. H. (2013). Sensorimotor synchronization: A review of recent research (2006–2012). *Psychonomic Bulletin & Review*, 20(3), 403-452.

---

## Implementation Notes

- All tap times are processed in milliseconds
- Beat times from annotation files are converted from seconds to milliseconds (×1000)
- Analyses are performed separately for each tempo segment within a trial
- The default number of initial beats removed is 3
