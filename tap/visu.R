library(dplyr)
library(data.table)
library(ggplot2)

df = fread("/Users/pdealcan/Documents/data/processed/final_features/tap.csv")
print(colnames(df))

#itic = inter tap interval
#varc = variability
#driftc = drift
#bpmc = performed bpm at best metric level
#bpm = official bpm, calculated for each stimulus
#confidence = confidence at which the metric level was determined (difference between the difference between 2 best tempos)
#

df = df %>%
  mutate(bpm = sapply(bpm, function(x) {
    c(80, 100, 133)[which.min(abs(c(80, 100, 133) - x))]
  })) %>%
  mutate(iti_bpm = 60000/itic) %>%
  filter(!is.na(bpmc))

df$bpm = unlist(df$bpm)

df %>%
  ggplot(aes(x = as.factor(bpm), y = iti_bpm)) +
    geom_boxplot(fill = "skyblue", alpha = 0.7) +
    labs(title = "ITI across BPM",
         x = "Official BPM",
         y = "BPM performed")

ggsave("./iti_bpm.png")

df %>%
  ggplot(aes(x = as.factor(bpm), y = iti_bpm)) +
    facet_wrap(~as.factor(metric_levelc))+
    geom_boxplot(fill = "skyblue", alpha = 0.7) +
    labs(title = "Metric level across performed BPM",
         x = "Performed metric level",
         y = "Performed BPM")

ggsave("./metric_level_and_bpm.png")

df %>%
  ggplot(aes(x = bpmc, y = driftc)) +
    geom_jitter(fill = "skyblue", alpha = 0.7) +
    ylim(c(-1000, 1000))+
    geom_smooth(method="lm")+
    labs(title = "Drift across performed bpm",
         x = "Performed bpm",
         y = "Drift")

ggsave("./drift_across_performed_bpm.png")

df %>%
  ggplot(aes(x = bpmc, y = varc)) +
    geom_jitter(fill = "skyblue", alpha = 0.7) +
    geom_smooth(method="lm")+
    ylim(c(0, 10))+
    labs(title = "Var across performed bpm",
         x = "Performed bpm",
         y = "var")

ggsave("./var_across_performed_bpm.png")

df %>%
  ggplot(aes(x = bpmc, y = angc)) +
    geom_jitter(fill = "skyblue", alpha = 0.7) +
    geom_smooth(method="lm")+
    ylim(c(0, 10))+
    labs(title = "Angle across performed bpm",
         x = "Performed bpm",
         y = "angle")

df %>%
  ggplot(aes(x = as.factor(bpm), y = angc)) +
    facet_wrap(~as.factor(metric_levelc))+
    geom_boxplot(fill = "skyblue", alpha = 0.7) +
    labs(title = "Angle level across performed BPM",
         x = "Official bpm level",
         y = "Performed BPM")

ggsave("./angle_across_performed_bpm.png")

df %>%
  group_by(bpm, metric_levelc) %>%
  summarise(count = length(metric_levelc)) %>%
  ggplot(aes(x = as.factor(bpm), y = count, fill=as.factor(metric_levelc), group=as.factor(metric_levelc)))+
    #facet_wrap(~metric_levelc)+
    geom_bar(stat="identity", position= position_dodge(1)) +
    labs(title = "Count of metric level per official bpm",
         x = "Metric level",
         y = "Count")

ggsave("./metric_copunt.png")

#Free tapping
df = fread("../../../../data/processed/final/processed_alicia_features.csv")
df = df %>%
  filter(stimName == "silence")
#itic      varc     driftc

df %>%
  ggplot(aes(x = 60000/itic)) +
    geom_density(fill = "skyblue", alpha = 0.7) +
    labs(title = "Beat for self-paced",
         x = "BPM",
         y = "Density")

ggsave("./density_iti_free_pace.png")

df %>%
  ggplot(aes(x = varc)) +
    geom_density(fill = "skyblue", alpha = 0.7) +
    labs(title = "Var for self-paced",
         x = "BPM",
         y = "Density")

ggsave("./density_var_free_pace.png")

df %>%
  ggplot(aes(x = driftc)) +
    geom_density(fill = "skyblue", alpha = 0.7) +
    labs(title = "Drift for self-paced",
         x = "BPM",
         y = "Density")

ggsave("./density_drift_free_pace.png")




