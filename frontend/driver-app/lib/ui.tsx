import { useFocusEffect } from "expo-router";
import { useCallback, useState, type ReactNode } from "react";
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, TextInput, type TextInputProps } from "react-native";
import { useAuth } from "./auth";

export const colors = { bg: "#020617", card: "#0b1736", blue: "#2563eb", text: "#f1f5f9", muted: "#94a3b8", warn: "#fcd34d" };
export const STATUS: Record<string, string> = { ASSIGNED: "Biriktirilgan", PICKED_UP: "Olib ketildi", IN_TRANSIT: "Yo'lda", DELIVERED: "Yetkazildi", CANCELLED: "Bekor qilingan" };
export const styles = StyleSheet.create({
  card: { backgroundColor: colors.card, borderRadius: 14, padding: 16, gap: 6 },
  title: { color: colors.text, fontSize: 22, fontWeight: "700" },
  text: { color: colors.text, fontSize: 16 },
  muted: { color: colors.muted },
  input: { backgroundColor: "#1e293b", color: "white", borderRadius: 10, padding: 14, fontSize: 16 },
});

export const Screen = ({ children, onRefresh, refreshing = false }: { children: ReactNode; onRefresh?: () => void; refreshing?: boolean }) => (
  <ScrollView style={{ backgroundColor: colors.bg }} contentContainerStyle={{ padding: 16, gap: 12, flexGrow: 1 }} keyboardShouldPersistTaps="handled"
    refreshControl={onRefresh ? <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor="white" /> : undefined}>
    {children}
  </ScrollView>
);
export const Button = ({ title, onPress, disabled }: { title: string; onPress: () => void; disabled?: boolean }) => (
  <Pressable accessibilityRole="button" disabled={disabled} onPress={onPress} style={{ backgroundColor: colors.blue, borderRadius: 12, padding: 16, opacity: disabled ? 0.5 : 1 }}>
    <Text style={{ color: "white", textAlign: "center", fontSize: 17, fontWeight: "600" }}>{title}</Text>
  </Pressable>
);
export const Input = (props: TextInputProps) => <TextInput placeholderTextColor={colors.muted} autoCapitalize="none" {...props} style={styles.input} />;
export const Message = ({ text }: { text: string }) => (text ? <Text accessibilityRole="alert" style={{ color: colors.warn }}>{text}</Text> : null);

// Ekran ochiq turganda yuklaydi va har 20 soniyada yangilaydi.
export function useData(path: string) {
  const { api } = useAuth();
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const reload = useCallback(async () => {
    setLoading(true);
    try {
      setData(await api(path));
      setError("");
    } catch (e) {
      setError((e as Error).message);
    }
    setLoading(false);
  }, [path]);
  useFocusEffect(useCallback(() => {
    reload();
    const timer = setInterval(reload, 20000);
    return () => clearInterval(timer);
  }, [reload]));
  return { data, error, loading, reload };
}
