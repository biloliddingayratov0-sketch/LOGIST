export type Row = Record<string, any> & { id: number };
export type Field = {
  name: string;
  label: string;
  type?: "text" | "email" | "number" | "date" | "datetime-local" | "select";
  options?: string[];
  source?: { path: string; label: (r: Row) => string };
  createOnly?: boolean;
  optional?: boolean;
};
export type Resource = {
  key: string;
  title: string;
  path: string;
  columns: string[];
  fields?: Field[];
  fixed?: Record<string, string>;
  edit?: boolean;
  archive?: boolean;
  toggle?: string;
  search?: boolean;
};

const ref = (n: string, label: string, path: string, show: (r: Row) => string): Field => ({ name: n, label, type: "select", source: { path, label: show } });
const text = (n: string, label: string): Field => ({ name: n, label });
const num = (n: string, label: string): Field => ({ name: n, label, type: "number" });
const date = (n: string, label: string): Field => ({ name: n, label, type: "date" });
const order = ref("order", "Buyurtma", "/orders/", (r) => r.number);
const delivery = ref("delivery", "Yetkazish", "/deliveries/", (r) => `#${r.id}`);

const users = (key: string, title: string, role: string): Resource => ({
  key, title, path: "/users/", fixed: { role }, search: true, edit: true, toggle: "is_active",
  columns: ["id", "email", "full_name", "email_verified", "is_active"],
  fields: [{ ...text("email", "Email"), type: "email", createOnly: true }, text("full_name", "Ism")],
});
const crud = (key: string, title: string, path: string, columns: string[], fields: Field[], search = false): Resource =>
  ({ key, title, path, columns, fields, edit: true, archive: true, search });

export const resources: Resource[] = [
  users("dispatchers", "Dispetcherlar", "DISPATCHER"),
  users("driver-users", "Haydovchi hisoblari", "DRIVER"),
  crud("drivers", "Haydovchilar", "/drivers/", ["id", "user_label", "license_number", "phone"],
    [ref("user", "Haydovchi hisobi", "/users/?role=DRIVER", (r) => r.email), text("license_number", "Guvohnoma"), text("phone", "Telefon"), { ...date("license_expires", "Guvohnoma muddati"), optional: true },
      { name: "is_active", label: "Faol", type: "select", options: ["true", "false"] }], true),
  crud("vehicles", "Transportlar", "/vehicles/", ["id", "plate_number", "model", "capacity_kg"],
    [text("plate_number", "Davlat raqami"), text("model", "Model"), num("capacity_kg", "Sig‘im (kg)"), { ...num("height_cm", "Balandlik (sm)"), optional: true }, { ...num("width_cm", "Kenglik (sm)"), optional: true }, { ...num("length_cm", "Uzunlik, tirkama bilan (sm)"), optional: true }, { ...num("gross_weight_kg", "To‘liq og‘irlik (kg)"), optional: true }, { ...num("axle_weight_kg", "O‘qqa og‘irlik (kg)"), optional: true }, { ...text("kind", "Turi"), optional: true },
      { name: "condition", label: "Texnik holat", type: "select", options: ["OK", "SERVICE", "BROKEN"] },
      { ...ref("driver", "Biriktirilgan haydovchi", "/drivers/", (r) => r.license_number), optional: true }], true),
  crud("orders", "Buyurtmalar", "/orders/", ["id", "number", "customer_name", "contact_phone", "destination_address", "weight_kg", "status", "price", "deadline"],
    [text("number", "Raqam"), text("customer_name", "Mijoz"), text("pickup_address", "Olish manzili"), text("destination_address", "Yetkazish manzili"), num("weight_kg", "Og‘irlik (kg)"),
      { ...text("cargo_description", "Yuk tavsifi"), optional: true }, num("price", "Narx"),
      { ...num("pickup_lat", "Yuklash kengligi"), optional: true }, { ...num("pickup_lng", "Yuklash uzunligi"), optional: true },
      { ...num("destination_lat", "Tushirish kengligi"), optional: true }, { ...num("destination_lng", "Tushirish uzunligi"), optional: true }, { ...text("deadline", "Muddat"), type: "datetime-local", optional: true }], true),
  crud("vehicle-documents", "Transport hujjatlari", "/vehicle-documents/", ["id", "vehicle_label", "kind", "number", "expires_on"],
    [ref("vehicle", "Transport", "/vehicles/", (r) => r.plate_number), text("kind", "Turi"), text("number", "Raqami"), date("expires_on", "Amal qilish muddati")]),
  crud("service-records", "Servis tarixi", "/service-records/", ["id", "vehicle_label", "done_on", "description", "cost"],
    [ref("vehicle", "Transport", "/vehicles/", (r) => r.plate_number), date("done_on", "Sana"), text("description", "Ish tavsifi"), num("cost", "Narx")]),
  { key: "deliveries", title: "Yetkazishlar", path: "/deliveries/", columns: ["id", "order_label", "driver_label", "vehicle_label", "status"],
    fields: [order, ref("driver", "Haydovchi", "/drivers/", (r) => `${r.license_number} (${r.phone})`), ref("vehicle", "Transport", "/vehicles/", (r) => r.plate_number)] },
  crud("places", "Joylar (parkovka, zapravka, radar)", "/places/", ["id", "kind", "name", "latitude", "longitude", "note"],
    [{ name: "kind", label: "Turi", type: "select", options: ["PARKING", "REST", "FUEL", "RADAR"] }, text("name", "Nomi"), num("latitude", "Kenglik"), num("longitude", "Uzunlik"), { ...text("note", "Izoh"), optional: true }], true),
  crud("routes", "Marshrutlar", "/routes/", ["id", "delivery", "distance_km"], [delivery, num("distance_km", "Masofa (km)")]),
  { key: "tracking", title: "Kuzatuv", path: "/tracking/", columns: ["id", "delivery", "latitude", "longitude", "recorded_at"] },
  crud("payments", "To‘lovlar", "/payments/", ["id", "order_label", "amount", "paid_on", "status"], [order, num("amount", "Summa"), date("paid_on", "Sana"), { name: "status", label: "To‘lov holati", type: "select", options: ["PAID", "PENDING", "CANCELLED"] }]),
  crud("expenses", "Xarajatlar", "/expenses/", ["id", "category", "amount", "spent_on", "status"], [text("category", "Turi"), num("amount", "Summa"), date("spent_on", "Sana"), { name: "status", label: "To‘lov holati", type: "select", options: ["PAID", "PENDING", "CANCELLED"] },
      { ...ref("driver", "Haydovchi (ixtiyoriy)", "/drivers/", (r) => r.license_number), optional: true },
      { ...ref("vehicle", "Transport (ixtiyoriy)", "/vehicles/", (r) => r.plate_number), optional: true }], true),
];
