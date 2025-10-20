library(dplyr)
library(data.table)
library(ggplot2)

df = fread("../../../../data/processed/final/processed_alicia_features.csv")
print(colnames(df))


#itic = inter tap interval
#varc = variability
#driftc = drift
#bpmc = performed bpm at best metric level
#bpm = official bpm, calculated for each stimulus
#confidence = confidence at which the metric level was determined (difference between the difference between 2 best tempos)
#

df_not_silent = df %>%
  mutate(bpm = sapply(bpm, function(x) {
    c("80", "100", "133")[which.min(abs(c(80, 100, 133) - x))]
  })) %>%
  mutate(iti_bpm = 60000/itic) %>%
  filter(!is.na(bpmc))
df_not_silent$bpm = unlist(df_not_silent$bpm)

df_silent = df %>%
  filter(stimName == "silence") %>%
  mutate(bpm = "free",
	 metric_levelc = "free",
	 iti_bpm = 60000/itic,
	 )

df = bind_rows(df_not_silent, df_silent)
df %>%
  ggplot(aes(x = as.factor(bpm), y = iti_bpm)) +
    geom_boxplot(fill = "skyblue", alpha = 0.7) +
    labs(title = "ITI across BPM",
         x = "Official BPM",
         y = "BPM performed")

ggsave("./iti_bpm_free.png")

df %>%
  ggplot(aes(x = as.factor(bpm), y = driftc)) +
    geom_boxplot(fill = "skyblue", alpha = 0.7) +
    ylim(c(-250, 250))+
    labs(title = "Drift across performed bpm",
         x = "Performed bpm",
         y = "Drift")

ggsave("./drift_across_performed_bpm_free.png")

df %>%
  ggplot(aes(x = as.factor(bpm), y = varc)) +
    geom_boxplot(fill = "skyblue", alpha = 0.7) +
    ylim(c(0, 10))+
    labs(title = "Var across performed bpm",
         x = "Performed bpm",
         y = "var")

ggsave("./var_across_performed_bpm_free.png")
