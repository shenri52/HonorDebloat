package fr.honordebloat.labelbridge;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

public final class MainActivity extends Activity {
    private static final int CREATE_JSON_FILE = 4102;

    private TextView statusView;
    private Button exportButton;
    private String inventoryJson;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        int padding = (int) (20 * getResources().getDisplayMetrics().density);
        layout.setPadding(padding, padding, padding, padding);

        TextView title = new TextView(this);
        title.setText("HonorDebloat — libellés Android");
        title.setTextSize(22);
        layout.addView(title);

        TextView explanation = new TextView(this);
        explanation.setText(
                "Cet outil lit les packages visibles pour l'utilisateur Android courant " +
                "et demande à Android leur libellé officiel dans la langue du téléphone.\n\n" +
                "Lecture seule : aucune application n'est désactivée ou désinstallée. " +
                "Aucun accès Internet, compte, numéro de série ou IMEI n'est demandé.\n\n" +
                "Le fichier exporté contient les noms et identifiants des applications installées. " +
                "Conserve-le localement et ne le publie pas."
        );
        explanation.setTextSize(16);
        explanation.setPadding(0, padding, 0, padding);
        layout.addView(explanation);

        Button scanButton = new Button(this);
        scanButton.setText("Lire les libellés");
        layout.addView(scanButton);

        exportButton = new Button(this);
        exportButton.setText("Exporter le JSON");
        exportButton.setEnabled(false);
        layout.addView(exportButton);

        statusView = new TextView(this);
        statusView.setText("Aucun inventaire généré.");
        statusView.setTextSize(15);
        statusView.setPadding(0, padding, 0, 0);
        layout.addView(statusView);

        setContentView(layout);

        scanButton.setOnClickListener(view -> collectLabels());
        exportButton.setOnClickListener(view -> chooseExportLocation());
    }

    private void collectLabels() {
        try {
            PackageManager packageManager = getPackageManager();
            List<ApplicationInfo> installed;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                installed = packageManager.getInstalledApplications(
                        PackageManager.ApplicationInfoFlags.of(0));
            } else {
                //noinspection deprecation
                installed = packageManager.getInstalledApplications(0);
            }

            List<ApplicationInfo> sorted = new ArrayList<>();
            for (ApplicationInfo info : installed) {
                // Do not add the temporary bridge itself to the HonorDebloat inventory.
                if (!getPackageName().equals(info.packageName)) {
                    sorted.add(info);
                }
            }
            sorted.sort(Comparator.comparing(info -> info.packageName));

            JSONArray packages = new JSONArray();
            for (ApplicationInfo info : sorted) {
                String packageName = info.packageName;
                CharSequence rawLabel = packageManager.getApplicationLabel(info);
                String label = rawLabel == null ? "" : rawLabel.toString().trim();
                boolean hasLabel = isUsableLabel(label, info);

                JSONObject item = new JSONObject();
                item.put("package", packageName);
                item.put("app_label", hasLabel ? label : JSONObject.NULL);
                item.put("app_label_source", hasLabel ? "package_manager" : "not_available");
                item.put("display_name", hasLabel ? label : packageName);
                item.put("display_name_source", hasLabel
                        ? "application_label" : "package_id_fallback");
                item.put("entry_type", "package");
                packages.put(item);
            }

            JSONObject root = new JSONObject();
            root.put("schema_version", 1);
            root.put("source", "android_package_manager");
            root.put("packages", packages);

            inventoryJson = root.toString(2);
            exportButton.setEnabled(true);
            statusView.setText(sorted.size() + " packages lus. Aucun changement effectué.");
        } catch (Exception exception) {
            inventoryJson = null;
            exportButton.setEnabled(false);
            statusView.setText("Échec de lecture : " + exception.getClass().getSimpleName());
        }
    }

    private static boolean isUsableLabel(String label, ApplicationInfo info) {
        if (label == null || label.isEmpty()) {
            return false;
        }
        // getApplicationLabel() may fall back to ApplicationInfo.name when no
        // human-readable label exists. Do not present that class name as a UI label.
        if (label.equals(info.packageName)) {
            return false;
        }
        return info.name == null || !label.equals(info.name);
    }

    private void chooseExportLocation() {
        if (inventoryJson == null) {
            statusView.setText("Génère d'abord l'inventaire.");
            return;
        }

        Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("application/json");
        intent.putExtra(Intent.EXTRA_TITLE, "honor_labels.json");
        startActivityForResult(intent, CREATE_JSON_FILE);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != CREATE_JSON_FILE || resultCode != RESULT_OK
                || data == null || data.getData() == null) {
            return;
        }

        Uri destination = data.getData();
        try (OutputStream output = getContentResolver().openOutputStream(destination)) {
            if (output == null) {
                throw new IllegalStateException("Destination inaccessible");
            }
            output.write(inventoryJson.getBytes(StandardCharsets.UTF_8));
            output.flush();
            statusView.setText("Export terminé. Fichier JSON enregistré localement.");
        } catch (Exception exception) {
            statusView.setText("Échec de l'export : " + exception.getClass().getSimpleName());
        }
    }
}
